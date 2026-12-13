import { useCallback, useEffect, useState } from 'react'
import { Download, Eye, FileText, FolderOpen, RefreshCw, Search, Trash2 } from 'lucide-react'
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

      {loading ? (
        <Loading label="Chargement des documents…" />
      ) : documents.length === 0 ? (
        <EmptyState
          icon={FolderOpen}
          title="Aucun document accessible"
          description="Aucun document ne correspond à vos filtres ou à vos permissions."
          action={<Link to="/upload" className="btn-primary">Importer un document</Link>}
        />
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
                {documents.map((document) => (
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
