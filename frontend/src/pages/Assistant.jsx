import { useCallback, useEffect, useRef, useState } from 'react'
import { Bot, Check, ChevronDown, Copy, Download, FileText, LoaderCircle, MessageSquarePlus, Send, ShieldAlert, Trash2, UserRound } from 'lucide-react'
import { useLocation } from 'react-router-dom'
import { ConfirmDialog, ErrorBanner, Loading } from '../components/ui'
import { useToast } from '../context/ToastContext'
import { assistantService } from '../services/assistantService'
import { extractError } from '../services/api'

const SUGGESTIONS = [
  'Quel client VPN faut-il utiliser ?',
  'Quelle est la politique de congés actuelle ?',
  'Quelle est la grille des salaires pour le niveau L4 ?',
  'Quel est le budget total 2026 de l’entreprise ?'
]

const TOPICS = ['Informatique', 'Ressources humaines', 'Confidentiel RH', 'Finance']

// Les citations longues sont remplacées par des numéros [1], [2]… dans le texte.
function readableAnswer(answer, citations) {
  let text = answer.split('\n\nSources :')[0]
  citations.forEach((citation, index) => {
    text = text.split(citation.citation).join(`[${index + 1}]`)
  })
  return text
}

function ElapsedTime() {
  const [seconds, setSeconds] = useState(0)
  useEffect(() => {
    const timer = setInterval(() => setSeconds((value) => value + 1), 1000)
    return () => clearInterval(timer)
  }, [])
  return (
    <div className="flex items-center gap-2 text-sm text-slate-500">
      <LoaderCircle className="h-4 w-4 animate-spin text-brand" />
      {seconds < 3 ? 'Recherche dans les documents autorisés…' : 'Rédaction de la réponse par le modèle local…'}
      <span className="tabular-nums text-slate-400">{seconds} s</span>
    </div>
  )
}

function formatTime(value) {
  if (!value) return ''
  return new Date(value).toLocaleString('fr-FR', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' })
}

function AnswerMessage({ payload }) {
  const citations = payload?.citations || []
  const sources = payload?.retrieved || []
  const [copied, setCopied] = useState(false)
  const text = readableAnswer(payload?.answer || '', citations)
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(text)
      setCopied(true)
      setTimeout(() => setCopied(false), 1500)
    } catch {
      setCopied(false)
    }
  }
  return (
    <div className="space-y-3">
      <div className={`rounded-xl border p-4 ${payload?.refused ? 'border-amber-200 bg-amber-50' : 'border-slate-200 bg-white'}`}>
        <div className="mb-2 flex items-center gap-2">
          {payload?.refused ? <ShieldAlert className="h-4 w-4 text-amber-600" /> : <Bot className="h-4 w-4 text-brand" />}
          <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
            {payload?.refused ? 'Réponse refusée' : 'Réponse fondée sur les sources'}
          </span>
          {!payload?.refused && (
            <button type="button" onClick={copy} className="ml-auto rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-brand" aria-label="Copier la réponse" title="Copier la réponse">
              {copied ? <Check className="h-4 w-4 text-green-600" /> : <Copy className="h-4 w-4" />}
            </button>
          )}
        </div>
        <p className="whitespace-pre-wrap text-sm leading-relaxed text-slate-800">{text}</p>
        {payload?.latency_seconds != null && (
          <p className="mt-3 text-xs text-slate-400">Temps de traitement : {payload.latency_seconds.toFixed(2)} s</p>
        )}
      </div>

      {citations.length > 0 && (
        <div>
          <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-500">Références</p>
          <div className="flex flex-wrap gap-2">
            {citations.map((citation, index) => (
              <span key={`${citation.chunk_id}-${index}`} title={citation.citation} className="rounded-lg border border-blue-200 bg-blue-50 px-2.5 py-1.5 text-xs text-blue-800">
                <b>[{index + 1}]</b> {citation.title} · v{citation.version} · {citation.section}
              </span>
            ))}
          </div>
        </div>
      )}

      {sources.length > 0 && (
        <div>
          <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
            Sources autorisées · {sources.length} passage{sources.length > 1 ? 's' : ''}
          </p>
          <div className="space-y-2">
            {sources.map((source, index) => (
              <details key={`${source.chunk_id}-${index}`} className="group rounded-lg border border-slate-200 bg-white">
                <summary className="flex cursor-pointer list-none items-start gap-2 px-3 py-2.5 text-sm">
                  <FileText className="mt-0.5 h-4 w-4 shrink-0 text-brand" />
                  <span className="min-w-0 flex-1">
                    <span className="block truncate font-medium text-slate-800">{source.title}</span>
                    <span className="block text-xs text-slate-500">
                      {source.department} · {source.confidentiality} · {source.section || `Page ${source.page_number ?? '—'}`}
                    </span>
                  </span>
                  <ChevronDown className="h-4 w-4 shrink-0 text-slate-400 transition group-open:rotate-180" />
                </summary>
                <div className="border-t border-slate-100 px-3 py-3 text-xs leading-relaxed text-slate-600">
                  <p>{source.snippet}</p>
                  <p className="mt-2 font-mono text-[11px] text-slate-400">
                    {source.doc_id} · v{source.version} · chunk {source.chunk_id} · score {(source.rerank_score ?? source.score).toFixed(3)}
                  </p>
                </div>
              </details>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

export default function Assistant() {
  const { show } = useToast()
  const [conversations, setConversations] = useState([])
  const [selectedId, setSelectedId] = useState(null)
  const [messages, setMessages] = useState([])
  const location = useLocation()
  const [question, setQuestion] = useState(location.state?.question || '')
  const [loading, setLoading] = useState(true)
  const [asking, setAsking] = useState(false)
  const [error, setError] = useState('')
  const [pendingDelete, setPendingDelete] = useState(null)
  const bottomRef = useRef(null)

  const loadMessages = useCallback(async (id) => {
    setMessages(await assistantService.messages(id))
  }, [])

  useEffect(() => {
    let active = true
    const init = async () => {
      try {
        const list = await assistantService.conversations()
        if (!active) return
        if (list.length) {
          setConversations(list)
          setSelectedId(list[0].id)
          await loadMessages(list[0].id)
        } else {
          const created = await assistantService.createConversation('Première conversation')
          if (!active) return
          setConversations([created])
          setSelectedId(created.id)
          setMessages([])
        }
      } catch (requestError) {
        if (active) setError(extractError(requestError))
      } finally {
        if (active) setLoading(false)
      }
    }
    init()
    return () => {
      active = false
    }
  }, [loadMessages])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const selectConversation = async (id) => {
    if (id === selectedId) return
    setSelectedId(id)
    setError('')
    try {
      await loadMessages(id)
    } catch (requestError) {
      setError(extractError(requestError))
    }
  }

  const newConversation = async () => {
    try {
      const created = await assistantService.createConversation('Nouvelle conversation')
      setConversations((current) => [created, ...current])
      setSelectedId(created.id)
      setMessages([])
      setQuestion('')
      show('Nouvelle conversation créée.')
    } catch (requestError) {
      setError(extractError(requestError))
    }
  }

  const send = async (event) => {
    event?.preventDefault()
    const text = question.trim()
    if (!text || asking) return
    setError('')
    setAsking(true)
    setQuestion('')
    const tempUser = { role: 'user', content: text, created_at: new Date().toISOString() }
    setMessages((current) => [...current, tempUser])
    try {
      const response = await assistantService.ask(text, selectedId)
      if (response.conversation_id !== selectedId) {
        setSelectedId(response.conversation_id)
        setConversations(await assistantService.conversations())
      }
      setMessages((current) => [
        ...current,
        { role: 'assistant', content: response.result.answer, payload: response.result, created_at: new Date().toISOString() }
      ])
    } catch (requestError) {
      setError(extractError(requestError))
      setMessages((current) => current.filter((item) => item !== tempUser))
    } finally {
      setAsking(false)
    }
  }

  const confirmDelete = async () => {
    if (!pendingDelete) return
    try {
      await assistantService.deleteConversation(pendingDelete)
      const list = await assistantService.conversations()
      setConversations(list)
      if (pendingDelete === selectedId) {
        if (list.length) {
          setSelectedId(list[0].id)
          await loadMessages(list[0].id)
        } else {
          const created = await assistantService.createConversation('Nouvelle conversation')
          setConversations([created])
          setSelectedId(created.id)
          setMessages([])
        }
      }
      show('Conversation supprimée.')
    } catch (requestError) {
      setError(extractError(requestError))
    } finally {
      setPendingDelete(null)
    }
  }

  const exportConversation = () => {
    const text = messages
      .map((item) => `## ${item.role === 'user' ? 'Question' : 'Réponse'}\n\n${item.payload?.answer || item.content}`)
      .join('\n\n')
    const link = window.document.createElement('a')
    link.href = URL.createObjectURL(new Blob([text], { type: 'text/markdown;charset=utf-8' }))
    link.download = 'conversation-seka.md'
    link.click()
    URL.revokeObjectURL(link.href)
  }

  if (loading) return <Loading label="Chargement des conversations…" />

  return (
    <div className="grid h-[calc(100vh-8rem)] min-h-[560px] gap-4 lg:grid-cols-[260px_1fr]">
      <aside className="card hidden overflow-hidden lg:flex lg:flex-col">
        <div className="border-b border-slate-200 p-3">
          <button type="button" onClick={newConversation} className="btn-primary w-full">
            <MessageSquarePlus className="h-4 w-4" />
            Nouvelle conversation
          </button>
        </div>
        <div className="flex-1 overflow-y-auto p-2">
          {conversations.map((conversation) => (
            <div key={conversation.id} className="group flex items-center gap-1">
              <button
                type="button"
                onClick={() => selectConversation(conversation.id)}
                className={`min-w-0 flex-1 rounded-lg px-3 py-2.5 text-left text-sm transition ${
                  conversation.id === selectedId ? 'bg-brand-light text-brand-dark' : 'hover:bg-slate-50'
                }`}
              >
                <span className="block truncate font-medium">{conversation.title}</span>
                <span className="block truncate text-xs text-slate-400">{conversation.message_count || 0} messages · {formatTime(conversation.updated_at)}</span>
              </button>
              <button
                type="button"
                onClick={() => setPendingDelete(conversation.id)}
                className="rounded-lg p-2 text-slate-400 opacity-0 transition hover:bg-red-50 hover:text-red-600 group-hover:opacity-100"
                aria-label="Supprimer la conversation"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            </div>
          ))}
        </div>
        <div className="border-t border-slate-200 p-3 text-xs leading-relaxed text-slate-500">
          Les réponses utilisent uniquement les documents autorisés pour votre profil.
        </div>
      </aside>

      <section className="card flex min-h-0 flex-col overflow-hidden">
        <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3 sm:px-6">
          <div>
            <h1 className="font-semibold text-navy">Assistant documentaire</h1>
            <p className="text-xs text-slate-500">RAG sécurisé · sources vérifiables</p>
          </div>
          {messages.length > 0 && (
            <button type="button" onClick={exportConversation} className="btn-secondary ml-auto mr-2">
              <Download className="h-4 w-4" />
              Exporter
            </button>
          )}
          <button type="button" onClick={newConversation} className="btn-secondary lg:hidden">
            <MessageSquarePlus className="h-4 w-4" />
            Nouveau
          </button>
        </div>

        <div className="flex-1 space-y-5 overflow-y-auto bg-slate-50/60 px-4 py-5 sm:px-6">
          <ErrorBanner message={error} onClose={() => setError('')} />
          {messages.length === 0 ? (
            <div className="animate-rise mx-auto max-w-2xl py-6 text-center">
              <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-gradient-to-br from-blue-500 to-violet-500 text-white shadow-xl shadow-blue-500/30">
                <Bot className="h-8 w-8" />
              </div>
              <h3 className="mt-4 text-2xl font-bold text-navy">Comment puis-je vous aider ?</h3>
              <p className="mt-1 text-sm text-slate-500">J’interroge uniquement les documents que vous êtes autorisé à consulter.</p>
              <div className="mt-6 grid gap-3 text-left sm:grid-cols-2">
                {SUGGESTIONS.map((suggestion, index) => (
                  <button
                    key={suggestion}
                    type="button"
                    onClick={() => setQuestion(suggestion)}
                    className="rounded-2xl border border-slate-200 bg-white p-4 transition hover:-translate-y-0.5 hover:border-brand hover:shadow-lg"
                  >
                    <span className="text-xs font-semibold uppercase tracking-wide text-brand">{TOPICS[index]}</span>
                    <span className="mt-1 block text-sm text-slate-700">{suggestion}</span>
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((message, index) => (
              <div key={`${message.created_at}-${index}`} className={`flex gap-3 ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                {message.role === 'assistant' && (
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-blue-500 to-violet-500 text-white shadow">
                    <Bot className="h-4 w-4" />
                  </div>
                )}
                <div className={`max-w-[85%] flex-1 ${message.role === 'user' ? 'sm:max-w-[70%]' : ''}`}>
                  {message.role === 'user' ? (
                    <div className="ml-auto rounded-xl rounded-br-sm bg-navy px-4 py-3 text-sm leading-relaxed text-white">
                      {message.content}
                    </div>
                  ) : (
                    <AnswerMessage payload={message.payload} />
                  )}
                </div>
                {message.role === 'user' && (
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-slate-200 text-slate-600">
                    <UserRound className="h-4 w-4" />
                  </div>
                )}
              </div>
            ))
          )}
          {asking && <ElapsedTime />}
          <div ref={bottomRef} />
        </div>

        <form onSubmit={send} className="border-t border-slate-200 bg-white p-3 sm:p-4">
          <div className="flex items-end gap-2">
            <textarea
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === 'Enter' && !event.shiftKey) {
                  event.preventDefault()
                  send(event)
                }
              }}
              rows={2}
              maxLength={1000}
              placeholder="Posez une question sur les documents autorisés…"
              className="input resize-none"
            />
            <button type="submit" className="btn-primary h-[52px] px-4" disabled={!question.trim() || asking} aria-label="Envoyer la question">
              {asking ? <LoaderCircle className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
            </button>
          </div>
          <p className="mt-2 text-xs text-slate-400">Entrée pour envoyer · Maj + Entrée pour un retour à la ligne.</p>
        </form>
      </section>

      <ConfirmDialog
        open={Boolean(pendingDelete)}
        title="Supprimer la conversation ?"
        message="Cette conversation et ses messages seront définitivement supprimés."
        confirmLabel="Supprimer"
        onConfirm={confirmDelete}
        onCancel={() => setPendingDelete(null)}
      />
    </div>
  )
}
