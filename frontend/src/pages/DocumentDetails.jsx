import { useCallback, useEffect, useState } from 'react'
import { ArrowLeft, Download, FileText, Pencil, ShieldCheck } from 'lucide-react'
import { Link, useParams } from 'react-router-dom'
import { Badge, Card, EmptyState, ErrorBanner, Field, Loading, Modal, PageHeader } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { documentService } from '../services/documentService'
import { extractError } from '../services/api'

const ROLES = ['employe', 'manager', 'rh', 'finance', 'it', 'admin']
const DEPARTMENTS = [
  { value: 'policy', label: 'Politique générale' },
  { value: 'hr', label: 'Ressources humaines' },
  { value: 'it', label: 'Informatique' },
  { value: 'finance', label: 'Finance' }
]
const CLASSIFICATIONS = ['public', 'internal', 'confidential', 'restricted']

function formatDate(value) {
  if (!value) return '—'
  return new Date(value).toLocaleDateString('fr-FR', { day: '2-digit', month: 'long', year: 'numeric' })
}

function formatSize(bytes) {
  if (!bytes) return '—'
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} Ko`
  return `${(bytes / 1024 / 1024).toFixed(2)} Mo`
}

function MetadataRow({ label, children }) {
  return (
    <div className="flex flex-col gap-1 border-b border-slate-100 py-3 sm:flex-row sm:gap-6">
      <dt className="w-52 shrink-0 text-xs font-semibold uppercase tracking-wide text-slate-500">{label}</dt>
      <dd className="text-sm text-slate-800">{children}</dd>
    </div>
  )
}

export default function DocumentDetails() {
  const { id } = useParams()
  const { has } = useAuth()
  const { show } = useToast()
  const [document, setDocument] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [editing, setEditing] = useState(false)
  const [busy, setBusy] = useState(false)
  const [form, setForm] = useState({ title: '', category: '', department: '', confidentiality: '', allowed_roles: [] })

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const data = await documentService.get(id)
      setDocument(data)
      setForm({
        title: data.title,
        category: data.category,
        department: data.department,
        confidentiality: data.confidentiality,
        allowed_roles: data.allowed_roles
      })
    } catch (requestError) {
      setError(extractError(requestError))
    } finally {
      setLoading(false)
    }
  }, [id])

  useEffect(() => {
    load()
  }, [load])

  const save = async (event) => {
    event.preventDefault()
    setBusy(true)
    try {
      const updated = await documentService.update(id, form)
      setDocument(updated)
      setEditing(false)
      show('Métadonnées mises à jour.')
    } catch (requestError) {
      setError(extractError(requestError))
    } finally {
      setBusy(false)
    }
  }

  if (loading) return <Loading label="Chargement du document…" />

  if (!document) {
    return (
      <div>
        <PageHeader title="Détail du document" />
        <ErrorBanner message={error} />
        <EmptyState icon={FileText} title="Document indisponible" description="Il n'existe pas ou vous n'avez pas le droit de le consulter." action={<Link className="btn-primary" to="/documents">Retour à la bibliothèque</Link>} />
      </div>
    )
  }

  return (
    <div>
      <PageHeader
        title={document.title}
        subtitle={`${document.category} · ${document.department} · version ${document.version}`}
        actions={
          <>
            <Link to="/documents" className="btn-secondary"><ArrowLeft className="h-4 w-4" />Bibliothèque</Link>
            <a href={documentService.downloadUrl(document.id)} className="btn-secondary"><Download className="h-4 w-4" />Télécharger</a>
            {has('update') && <button type="button" onClick={() => setEditing(true)} className="btn-primary"><Pencil className="h-4 w-4" />Modifier</button>}
          </>
        }
      />
      <ErrorBanner message={error} onClose={() => setError('')} />

      <div className="grid gap-6 lg:grid-cols-[1.15fr_1fr]">
        <Card className="overflow-hidden">
          <div className="border-b border-slate-200 px-5 py-4">
            <h3 className="font-semibold text-navy">Aperçu du PDF</h3>
            <p className="text-xs text-slate-500">Le fichier est servi par l'API avec vérification des droits.</p>
          </div>
          {document.preview_available ? (
            <iframe
              title={`Aperçu de ${document.title}`}
              src={documentService.previewUrl(document.id)}
              className="h-[560px] w-full bg-slate-100"
            />
          ) : (
            <EmptyState icon={FileText} title="Aperçu indisponible" description="Le fichier source n'est plus présent sur le serveur." />
          )}
        </Card>

        <div className="space-y-6">
          <Card className="p-5">
            <div className="mb-3 flex items-center gap-2">
              <ShieldCheck className="h-5 w-5 text-brand" />
              <h3 className="font-semibold text-navy">Informations du document</h3>
            </div>
            <dl>
              <MetadataRow label="Identifiant"><span className="font-mono text-xs">{document.id}</span></MetadataRow>
              <MetadataRow label="Fichier source">{document.source_file || '—'}</MetadataRow>
              <MetadataRow label="Catégorie">{document.category}</MetadataRow>
              <MetadataRow label="Département">{document.department}</MetadataRow>
              <MetadataRow label="Date d'importation">{formatDate(document.date)}</MetadataRow>
              <MetadataRow label="Taille du fichier">{formatSize(document.size_bytes)}</MetadataRow>
              <MetadataRow label="Type de fichier">{document.file_type?.toUpperCase()}</MetadataRow>
              <MetadataRow label="Classification"><Badge tone={document.confidentiality === 'restricted' ? 'red' : 'blue'}>{document.confidentiality}</Badge></MetadataRow>
              <MetadataRow label="Pages">{document.pages || '—'}</MetadataRow>
              <MetadataRow label="Passages indexés">{document.chunks}</MetadataRow>
              <MetadataRow label="Statut d'indexation"><Badge tone={document.status === 'current' ? 'green' : 'amber'}>{document.status}</Badge></MetadataRow>
            </dl>
          </Card>

          <Card className="p-5">
            <h3 className="font-semibold text-navy">Permissions d'accès</h3>
            <p className="mt-1 text-xs text-slate-500">Rôles autorisés par l'ACL du document.</p>
            <div className="mt-3 flex flex-wrap gap-2">
              {document.allowed_roles.map((role) => <Badge key={role} tone="blue">{role}</Badge>)}
            </div>
            {document.sections?.length > 0 && (
              <>
                <p className="mt-5 text-xs font-semibold uppercase tracking-wide text-slate-500">Sections indexées</p>
                <p className="mt-2 text-sm text-slate-600">{document.sections.slice(0, 12).join(' · ')}</p>
              </>
            )}
          </Card>
        </div>
      </div>

      <Modal
        open={editing}
        title="Modifier les métadonnées"
        onClose={() => setEditing(false)}
        footer={
          <>
            <button type="button" className="btn-secondary" onClick={() => setEditing(false)} disabled={busy}>Annuler</button>
            <button type="submit" form="edit-document" className="btn-primary" disabled={busy}>{busy ? 'Enregistrement…' : 'Enregistrer'}</button>
          </>
        }
      >
        <form id="edit-document" onSubmit={save} className="space-y-4">
          <Field label="Nom du document">
            <input className="input" value={form.title} onChange={(event) => setForm({ ...form, title: event.target.value })} />
          </Field>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Catégorie">
              <input className="input" value={form.category} onChange={(event) => setForm({ ...form, category: event.target.value })} />
            </Field>
            <Field label="Département">
              <select className="input" value={form.department} onChange={(event) => setForm({ ...form, department: event.target.value })}>
                {DEPARTMENTS.map((item) => <option key={item.value} value={item.value}>{item.label}</option>)}
              </select>
            </Field>
          </div>
          <Field label="Classification">
            <select className="input" value={form.confidentiality} onChange={(event) => setForm({ ...form, confidentiality: event.target.value })}>
              {CLASSIFICATIONS.map((item) => <option key={item} value={item}>{item}</option>)}
            </select>
          </Field>
          <div>
            <p className="label">Rôles autorisés</p>
            <div className="flex flex-wrap gap-2">
              {ROLES.map((role) => {
                const active = form.allowed_roles.includes(role)
                return (
                  <button
                    key={role}
                    type="button"
                    onClick={() => setForm({
                      ...form,
                      allowed_roles: active ? form.allowed_roles.filter((item) => item !== role) : [...form.allowed_roles, role]
                    })}
                    className={`rounded-lg border px-3 py-2 text-xs font-semibold ${active ? 'border-brand bg-brand-light text-brand-dark' : 'border-slate-200 text-slate-600'}`}
                  >
                    {role}
                  </button>
                )
              })}
            </div>
          </div>
        </form>
      </Modal>
    </div>
  )
}
