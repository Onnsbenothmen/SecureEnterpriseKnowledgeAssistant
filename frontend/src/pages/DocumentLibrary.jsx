import { useCallback, useEffect, useState } from 'react'
import { Download, Eye, FileText, FolderOpen, LayoutGrid, List, RefreshCw, Search, Trash2 } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Badge, Card, ConfirmDialog, EmptyState, ErrorBanner, Field, Loading, PageHeader } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { documentService } from '../services/documentService'
import { extractError } from '../services/api'

const TONES = { public: 'green', internal: 'blue', confidential: 'amber', restricted: 'red' }

function formatDate(value) {
  if (!value) return '—'
  return new Date(value).toLocaleDateString('fr-FR', { day: '2-digit', month: 'short', year: 'numeric' })
}

export default function DocumentLibrary() {
  const { has } = useAuth()
  const { show } = useToast()
  const [documents, setDocuments] = useState([])
  const [filters, setFilters] = useState({ categories: [], departments: [], roles: [] })
  const [query, setQuery] = useState('')
  const [category, setCategory] = useState('')
  const [department, setDepartment] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [pendingDelete, setPendingDelete] = useState(null)
  const [busy, setBusy] = useState(false)
  const [level, setLevel] = useState('')
  const [view, setView] = useState('cards')
  const shown = level ? documents.filter((item) => item.confidentiality === level) : documents

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const [rows, availableFilters] = await Promise.all([
        documentService.list({ q: query, category, department }),
        documentService.filters()
      ])
      setDocuments(rows)
      setFilters(availableFilters)
    } catch (requestError) {
      setError(extractError(requestError))
    } finally {
      setLoading(false)
    }
  }, [query, category, department])

  useEffect(() => {
    const timer = window.setTimeout(load, 250)
    return () => window.clearTimeout(timer)
  }, [load])

  const confirmDelete = async () => {
    setBusy(true)
    try {
      await documentService.remove(pendingDelete.id)
      show(`Document « ${pendingDelete.title} » supprimé de l'index.`)
      setPendingDelete(null)
      await load()
    } catch (requestError) {
      setError(extractError(requestError))
      setPendingDelete(null)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div>
      <PageHeader
        title="Bibliothèque documentaire"
        subtitle="Documents que vous êtes autorisé à consulter, d'après votre rôle et les ACL."
        actions={
          <>
            <button type="button" className="btn-secondary" onClick={load}>
              <RefreshCw className="h-4 w-4" />
              Actualiser
            </button>
            <Link to="/upload" className="btn-primary">
              <FileText className="h-4 w-4" />
              Importer un document
            </Link>
          </>
        }
      />
      <ErrorBanner message={error} onClose={() => setError('')} />

      <Card className="mb-5 p-4">
        <div className="grid gap-3 md:grid-cols-[1fr_200px_200px]">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Rechercher un document…"
              className="input pl-10"
            />
          </div>
          <Field label="Catégorie">
            <select className="input" value={category} onChange={(event) => setCategory(event.target.value)}>
              <option value="">Toutes les catégories</option>
              {filters.categories.map((item) => <option key={item} value={item}>{item}</option>)}
            </select>
          </Field>
          <Field label="Département">
            <select className="input" value={department} onChange={(event) => setDepartment(event.target.value)}>
              <option value="">Tous les départements</option>
              {filters.departments.map((item) => <option key={item} value={item}>{item}</option>)}
            </select>
          </Field>
        </div>
      </Card>

      <div className="mb-4 flex flex-wrap items-center gap-2">
        {['', 'public', 'internal', 'confidential', 'restricted'].map((item) => (
          <button
            key={item || 'all'}
            type="button"
            onClick={() => setLevel(item)}
            className={`rounded-full border px-3.5 py-1.5 text-xs font-semibold transition ${level === item ? 'border-transparent bg-navy text-white' : 'border-slate-200 bg-white text-slate-600 hover:border-brand'}`}
          >
            {item || 'Tous'} · {item ? documents.filter((doc) => doc.confidentiality === item).length : documents.length}
          </button>
        ))}
        <div className="ml-auto flex gap-1">
          <button type="button" onClick={() => setView('cards')} className={`rounded-lg p-2 ${view === 'cards' ? 'bg-brand text-white' : 'text-slate-500 hover:bg-slate-100'}`} aria-label="Vue en cartes" title="Cartes">
            <LayoutGrid className="h-4 w-4" />
          </button>
          <button type="button" onClick={() => setView('table')} className={`rounded-lg p-2 ${view === 'table' ? 'bg-brand text-white' : 'text-slate-500 hover:bg-slate-100'}`} aria-label="Vue en tableau" title="Tableau">
            <List className="h-4 w-4" />
          </button>
        </div>
      </div>

      {loading ? (
        <Loading label="Chargement des documents…" />
      ) : shown.length === 0 ? (
        <EmptyState
          icon={FolderOpen}
          title="Aucun document accessible"
          description="Aucun document ne correspond à vos filtres ou à vos permissions."
          action={<Link to="/upload" className="btn-primary">Importer un document</Link>}
        />
      ) : view === 'cards' ? (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {shown.map((document) => (
            <Link key={document.id} to={`/documents/${document.id}`} className="card group p-5 transition hover:-translate-y-1 hover:border-brand hover:shadow-xl">
              <div className="flex items-start justify-between">
                <div className="rounded-xl bg-gradient-to-br from-blue-500 to-indigo-500 p-3 text-white shadow-lg">
                  <FileText className="h-5 w-5" />
                </div>
                <Badge tone={TONES[document.confidentiality] || 'slate'}>{document.confidentiality}</Badge>
              </div>
              <h3 className="mt-4 font-semibold text-navy group-hover:text-brand">{document.title}</h3>
              <p className="mt-1 text-xs text-slate-500">{document.department} · {formatDate(document.date)}</p>
              <div className="mt-3 flex flex-wrap gap-1">
                {document.allowed_roles.map((role) => (
                  <span key={role} className="rounded-md bg-slate-100 px-2 py-0.5 text-[11px] text-slate-600">{role}</span>
                ))}
              </div>
            </Link>
          ))}
        </div>
      ) : (
        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full min-w-[900px] border-collapse">
              <thead className="bg-slate-50">
                <tr>
                  <th className="table-head">Document</th>
                  <th className="table-head">Catégorie</th>
                  <th className="table-head">Département</th>
                  <th className="table-head">Ajouté le</th>
                  <th className="table-head">Type</th>
                  <th className="table-head">Classification</th>
                  <th className="table-head">Autorisés</th>
                  <th className="table-head">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {shown.map((document) => (
                  <tr key={document.id} className="hover:bg-slate-50/70">
                    <td className="table-cell">
                      <Link to={`/documents/${document.id}`} className="flex items-center gap-3 font-medium text-navy hover:text-brand">
                        <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-blue-50 text-brand">
                          <FileText className="h-4 w-4" />
                        </div>
                        <div className="min-w-0">
                          <p className="max-w-[280px] truncate">{document.title}</p>
                          <p className="text-xs text-slate-400">{document.source_file} · {document.chunks} chunks</p>
                        </div>
                      </Link>
                    </td>
                    <td className="table-cell">{document.category}</td>
                    <td className="table-cell">{document.department}</td>
                    <td className="table-cell">{formatDate(document.date)}</td>
                    <td className="table-cell uppercase">{document.file_type}</td>
                    <td className="table-cell"><Badge tone={TONES[document.confidentiality] || 'slate'}>{document.confidentiality}</Badge></td>
                    <td className="table-cell">
                      <div className="flex max-w-[170px] flex-wrap gap-1">
                        {document.allowed_roles.map((role) => <Badge key={role} tone="blue">{role}</Badge>)}
                      </div>
                    </td>
                    <td className="table-cell">
                      <div className="flex items-center gap-1">
                        <Link to={`/documents/${document.id}`} className="rounded-lg p-2 text-slate-500 hover:bg-blue-50 hover:text-brand" title="Voir le détail">
                          <Eye className="h-4 w-4" />
                        </Link>
                        <a href={documentService.downloadUrl(document.id)} className="rounded-lg p-2 text-slate-500 hover:bg-blue-50 hover:text-brand" title="Télécharger">
                          <Download className="h-4 w-4" />
                        </a>
                        {has('delete') && (
                          <button type="button" onClick={() => setPendingDelete(document)} className="rounded-lg p-2 text-slate-500 hover:bg-red-50 hover:text-red-600" title="Supprimer">
                            <Trash2 className="h-4 w-4" />
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      <ConfirmDialog
        open={Boolean(pendingDelete)}
        title="Supprimer ce document ?"
        message={`Le document « ${pendingDelete?.title || ''} » sera retiré de l'index vectoriel et son fichier archivé. Cette action est journalisée.`}
        confirmLabel="Supprimer le document"
        onConfirm={confirmDelete}
        onCancel={() => setPendingDelete(null)}
        busy={busy}
      />
    </div>
  )
}
