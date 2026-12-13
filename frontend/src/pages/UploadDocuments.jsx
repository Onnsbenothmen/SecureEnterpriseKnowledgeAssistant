import { useCallback, useEffect, useRef, useState } from 'react'
import { CheckCircle2, FileUp, LockKeyhole, UploadCloud } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Badge, Card, EmptyState, ErrorBanner, Field, PageHeader } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { documentService } from '../services/documentService'
import { extractError } from '../services/api'

const DEPARTMENTS = [
  { value: 'policy', label: 'Politique générale' },
  { value: 'hr', label: 'Ressources humaines' },
  { value: 'it', label: 'Informatique' },
  { value: 'finance', label: 'Finance' }
]
const CLASSIFICATIONS = ['public', 'internal', 'confidential', 'restricted']
const ROLES = ['employe', 'manager', 'rh', 'finance', 'it', 'admin']
const MAX_SIZE = 25 * 1024 * 1024

export default function UploadDocuments() {
  const { has } = useAuth()
  const { show } = useToast()
  const inputRef = useRef(null)
  const [file, setFile] = useState(null)
  const [dragging, setDragging] = useState(false)
  const [title, setTitle] = useState('')
  const [category, setCategory] = useState('Général')
  const [department, setDepartment] = useState('policy')
  const [confidentiality, setConfidentiality] = useState('internal')
  const [allowedRoles, setAllowedRoles] = useState(['admin'])
  const [progress, setProgress] = useState(0)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)

  useEffect(() => {
    if (file && !title) setTitle(file.name.replace(/\.pdf$/i, '').replace(/[_-]+/g, ' '))
  }, [file, title])

  const chooseFile = useCallback((candidate) => {
    setError('')
    setResult(null)
    if (!candidate) return
    if (!candidate.name.toLowerCase().endsWith('.pdf')) {
      setError('Seuls les fichiers PDF sont acceptés.')
      return
    }
    if (candidate.size > MAX_SIZE) {
      setError('Le fichier dépasse la limite de 25 Mo.')
      return
    }
    setFile(candidate)
  }, [])

  if (!has('upload')) {
    return (
      <div>
        <PageHeader title="Importer des documents" subtitle="Ajouter un PDF au corpus indexé." />
        <EmptyState
          icon={LockKeyhole}
          title="Import non autorisé"
          description="Votre rôle ne permet pas d'importer de documents. Contactez un administrateur."
        />
      </div>
    )
  }

  const submit = async (event) => {
    event.preventDefault()
    if (!file) {
      setError('Sélectionnez un fichier PDF.')
      return
    }
    if (!allowedRoles.length) {
      setError('Sélectionnez au moins un rôle autorisé.')
      return
    }
    setBusy(true)
    setProgress(0)
    setError('')
    setResult(null)
    const form = new FormData()
    form.append('file', file)
    form.append('title', title)
    form.append('category', category)
    form.append('department', department)
    form.append('confidentiality', confidentiality)
    allowedRoles.forEach((role) => form.append('allowed_roles', role))
    try {
      const uploaded = await documentService.upload(form, (eventProgress) => {
        if (eventProgress.total) setProgress(Math.round((eventProgress.loaded * 100) / eventProgress.total))
      })
      setProgress(100)
      setResult(uploaded)
      setFile(null)
      setTitle('')
      show(`Document indexé : ${uploaded.chunks} passages extraits.`)
    } catch (requestError) {
      setError(extractError(requestError))
      setProgress(0)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div>
      <PageHeader
        title="Importer des documents"
        subtitle="PDF → extraction du texte → découpage → embeddings → ChromaDB → métadonnées."
        actions={<Link to="/documents" className="btn-secondary">Retour à la bibliothèque</Link>}
      />
      <ErrorBanner message={error} onClose={() => setError('')} />

      <div className="grid gap-6 lg:grid-cols-[1.2fr_1fr]">
        <Card className="p-5">
          <form onSubmit={submit} className="space-y-5">
            <div
              onDragOver={(event) => { event.preventDefault(); setDragging(true) }}
              onDragLeave={() => setDragging(false)}
              onDrop={(event) => {
                event.preventDefault()
                setDragging(false)
                chooseFile(event.dataTransfer.files?.[0])
              }}
              className={`flex flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-10 text-center transition ${
                dragging ? 'border-brand bg-blue-50' : 'border-slate-300 bg-slate-50'
              }`}
            >
              <UploadCloud className="mb-3 h-10 w-10 text-brand" />
              <p className="text-sm font-semibold text-navy">Glissez un PDF ici ou sélectionnez un fichier</p>
              <p className="mt-1 text-xs text-slate-500">PDF uniquement · 25 Mo maximum</p>
              <input
                ref={inputRef}
                type="file"
                accept="application/pdf,.pdf"
                className="hidden"
                onChange={(event) => chooseFile(event.target.files?.[0])}
              />
              <button type="button" onClick={() => inputRef.current?.click()} className="btn-secondary mt-4">
                Choisir un fichier
              </button>
              {file && (
                <div className="mt-4 flex items-center gap-2 rounded-lg bg-white px-3 py-2 text-sm text-slate-700 shadow-sm">
                  <FileUp className="h-4 w-4 text-brand" />
                  <span className="max-w-[260px] truncate">{file.name}</span>
                  <span className="text-xs text-slate-400">{(file.size / 1024 / 1024).toFixed(2)} Mo</span>
                </div>
              )}
            </div>

            {(busy || progress > 0) && (
              <div>
                <div className="mb-1 flex justify-between text-xs text-slate-500">
                  <span>Envoi et indexation…</span>
                  <span>{progress} %</span>
                </div>
                <div className="h-2 overflow-hidden rounded-full bg-slate-200">
                  <div className="h-full rounded-full bg-brand transition-all" style={{ width: `${progress}%` }} />
                </div>
              </div>
            )}

            <div className="grid gap-4 sm:grid-cols-2">
              <div className="sm:col-span-2">
                <Field label="Nom du document">
                  <input className="input" value={title} onChange={(event) => setTitle(event.target.value)} required />
                </Field>
              </div>
              <Field label="Catégorie">
                <input className="input" value={category} onChange={(event) => setCategory(event.target.value)} />
              </Field>
              <Field label="Département">
                <select className="input" value={department} onChange={(event) => setDepartment(event.target.value)}>
                  {DEPARTMENTS.map((item) => <option key={item.value} value={item.value}>{item.label}</option>)}
                </select>
              </Field>
              <Field label="Classification">
                <select className="input" value={confidentiality} onChange={(event) => setConfidentiality(event.target.value)}>
                  {CLASSIFICATIONS.map((item) => <option key={item} value={item}>{item}</option>)}
                </select>
              </Field>
            </div>

            <div>
              <p className="label">Rôles autorisés</p>
              <div className="flex flex-wrap gap-2">
                {ROLES.map((role) => {
                  const active = allowedRoles.includes(role)
                  return (
                    <button
                      key={role}
                      type="button"
                      onClick={() => setAllowedRoles((current) => active ? current.filter((item) => item !== role) : [...current, role])}
                      className={`rounded-lg border px-3 py-2 text-xs font-semibold transition ${
                        active ? 'border-brand bg-brand-light text-brand-dark' : 'border-slate-200 bg-white text-slate-600 hover:border-slate-300'
                      }`}
                    >
                      {role}
                    </button>
                  )
                })}
              </div>
            </div>

            <button type="submit" className="btn-primary w-full" disabled={busy || !file}>
              {busy ? 'Import en cours…' : 'Importer et indexer'}
            </button>
          </form>
        </Card>

        <div className="space-y-5">
          <Card className="p-5">
            <h3 className="font-semibold text-navy">Traitement appliqué</h3>
            <ol className="mt-4 space-y-3 text-sm text-slate-600">
              {[
                'Validation du fichier PDF',
                'Extraction page par page',
                'Découpage en passages indexables',
                'Calcul des embeddings',
                'Écriture dans ChromaDB avec les ACL'
              ].map((step, index) => (
                <li key={step} className="flex items-start gap-3">
                  <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-blue-50 text-xs font-bold text-brand">{index + 1}</span>
                  <span>{step}</span>
                </li>
              ))}
            </ol>
          </Card>

          {result && (
            <Card className="border-emerald-200 bg-emerald-50/60 p-5">
              <div className="flex items-center gap-2 text-emerald-700">
                <CheckCircle2 className="h-5 w-5" />
                <p className="font-semibold">Import terminé</p>
              </div>
              <p className="mt-2 text-sm text-slate-700">{result.title}</p>
              <div className="mt-3 flex flex-wrap gap-2">
                <Badge tone="green">{result.status}</Badge>
                <Badge tone="blue">{result.chunks} passages</Badge>
                <Badge tone="slate">{result.pages} pages</Badge>
              </div>
              <Link to={`/documents/${result.id}`} className="btn-secondary mt-4">
                Voir le document
              </Link>
            </Card>
          )}
        </div>
      </div>
    </div>
  )
}
