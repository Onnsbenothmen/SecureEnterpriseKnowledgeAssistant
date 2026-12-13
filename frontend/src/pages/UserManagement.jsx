import { useCallback, useEffect, useMemo, useState } from 'react'
import { LockKeyhole, Pencil, Plus, Search, Trash2, UserCog } from 'lucide-react'
import { Badge, Card, ConfirmDialog, EmptyState, ErrorBanner, Field, Loading, Modal, PageHeader } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { extractError } from '../services/api'
import { userService } from '../services/userService'

const EMPTY_FORM = { name: '', email: '', role: 'employe', department: 'policy', job_title: '', is_active: true }

function formatDate(value) {
  if (!value) return '—'
  return new Date(value).toLocaleDateString('fr-FR', { day: '2-digit', month: 'short', year: 'numeric' })
}

export default function UserManagement() {
  const { user, has } = useAuth()
  const { show } = useToast()
  const [data, setData] = useState({ users: [], roles: [], departments: [] })
  const [query, setQuery] = useState('')
  const [roleFilter, setRoleFilter] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [editing, setEditing] = useState(null)
  const [form, setForm] = useState(EMPTY_FORM)
  const [busy, setBusy] = useState(false)
  const [pendingDelete, setPendingDelete] = useState(null)

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      setData(await userService.list())
    } catch (requestError) {
      setError(extractError(requestError))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    if (has('manage_users')) load()
    else setLoading(false)
  }, [has, load])

  const rows = useMemo(() => data.users.filter((item) => {
    const needle = query.trim().toLowerCase()
    return (!needle || `${item.name} ${item.email}`.toLowerCase().includes(needle))
      && (!roleFilter || item.role === roleFilter)
  }), [data.users, query, roleFilter])

  if (!has('manage_users')) {
    return (
      <div>
        <PageHeader title="Gestion des utilisateurs" />
        <EmptyState icon={LockKeyhole} title="Accès réservé aux administrateurs" description="Votre rôle ne permet pas de gérer les comptes utilisateurs." />
      </div>
    )
  }

  const openCreate = () => {
    setEditing({ mode: 'create' })
    setForm({ ...EMPTY_FORM, department: data.departments[0] || 'policy' })
  }

  const openEdit = (item) => {
    setEditing({ mode: 'edit', id: item.id })
    setForm({
      name: item.name,
      email: item.email,
      role: item.role,
      department: item.department,
      job_title: item.job_title || '',
      is_active: item.is_active
    })
  }

  const save = async (event) => {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      if (editing.mode === 'create') {
        await userService.create({ name: form.name, email: form.email, role: form.role, department: form.department, job_title: form.job_title })
        show('Utilisateur créé avec le mot de passe initial de démonstration.')
      } else {
        await userService.update(editing.id, form)
        show('Utilisateur mis à jour.')
      }
      setEditing(null)
      await load()
    } catch (requestError) {
      setError(extractError(requestError))
    } finally {
      setBusy(false)
    }
  }

  const confirmDelete = async () => {
    setBusy(true)
    setError('')
    try {
      await userService.remove(pendingDelete.id)
      show(`Utilisateur « ${pendingDelete.name} » supprimé.`)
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
        title="Gestion des utilisateurs"
        subtitle="Créez, modifiez et désactivez les comptes de l'organisation."
        actions={<button type="button" onClick={openCreate} className="btn-primary"><Plus className="h-4 w-4" />Ajouter un utilisateur</button>}
      />
      <ErrorBanner message={error} onClose={() => setError('')} />

      <Card className="mb-5 p-4">
        <div className="grid gap-3 sm:grid-cols-[1fr_220px]">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input className="input pl-10" placeholder="Rechercher par nom ou e-mail…" value={query} onChange={(event) => setQuery(event.target.value)} />
          </div>
          <select className="input" value={roleFilter} onChange={(event) => setRoleFilter(event.target.value)}>
            <option value="">Tous les rôles</option>
            {data.roles.map((role) => <option key={role} value={role}>{role}</option>)}
          </select>
        </div>
      </Card>

      {loading ? (
        <Loading label="Chargement des utilisateurs…" />
      ) : rows.length === 0 ? (
        <EmptyState icon={UserCog} title="Aucun utilisateur trouvé" description="Modifiez les filtres ou ajoutez un compte." />
      ) : (
        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full min-w-[860px] border-collapse">
              <thead className="bg-slate-50">
                <tr>
                  <th className="table-head">Utilisateur</th>
                  <th className="table-head">Rôle</th>
                  <th className="table-head">Département</th>
                  <th className="table-head">Statut</th>
                  <th className="table-head">Créé le</th>
                  <th className="table-head">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {rows.map((item) => (
                  <tr key={item.id} className="hover:bg-slate-50/70">
                    <td className="table-cell">
                      <p className="font-medium text-navy">{item.name}</p>
                      <p className="text-xs text-slate-500">{item.email}</p>
                      <p className="text-xs text-slate-400">{item.job_title}</p>
                    </td>
                    <td className="table-cell"><Badge tone={item.role === 'admin' ? 'blue' : 'slate'}>{item.role}</Badge></td>
                    <td className="table-cell">{item.department}</td>
                    <td className="table-cell"><Badge tone={item.is_active ? 'green' : 'red'}>{item.is_active ? 'Actif' : 'Inactif'}</Badge></td>
                    <td className="table-cell">{formatDate(item.created_at)}</td>
                    <td className="table-cell">
                      <div className="flex gap-1">
                        <button type="button" onClick={() => openEdit(item)} className="rounded-lg p-2 text-slate-500 hover:bg-blue-50 hover:text-brand" title="Modifier">
                          <Pencil className="h-4 w-4" />
                        </button>
                        <button
                          type="button"
                          onClick={() => setPendingDelete(item)}
                          disabled={item.id === user?.id}
                          className="rounded-lg p-2 text-slate-500 hover:bg-red-50 hover:text-red-600 disabled:opacity-30"
                          title="Supprimer"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      <Modal
        open={Boolean(editing)}
        title={editing?.mode === 'create' ? 'Ajouter un utilisateur' : 'Modifier un utilisateur'}
        onClose={() => setEditing(null)}
        footer={
          <>
            <button type="button" className="btn-secondary" onClick={() => setEditing(null)} disabled={busy}>Annuler</button>
            <button type="submit" form="user-form" className="btn-primary" disabled={busy}>{busy ? 'Enregistrement…' : 'Enregistrer'}</button>
          </>
        }
      >
        <form id="user-form" onSubmit={save} className="space-y-4">
          <Field label="Nom complet">
            <input className="input" value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} required />
          </Field>
          <Field label="Adresse e-mail">
            <input type="email" className="input" value={form.email} onChange={(event) => setForm({ ...form, email: event.target.value })} required />
          </Field>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Rôle">
              <select className="input" value={form.role} onChange={(event) => setForm({ ...form, role: event.target.value })}>
                {data.roles.map((role) => <option key={role} value={role}>{role}</option>)}
              </select>
            </Field>
            <Field label="Département">
              <select className="input" value={form.department} onChange={(event) => setForm({ ...form, department: event.target.value })}>
                {data.departments.map((item) => <option key={item} value={item}>{item}</option>)}
              </select>
            </Field>
          </div>
          <Field label="Intitulé du poste">
            <input className="input" value={form.job_title} onChange={(event) => setForm({ ...form, job_title: event.target.value })} />
          </Field>
          {editing?.mode === 'edit' && (
            <label className="flex items-center gap-2 text-sm text-slate-700">
              <input type="checkbox" checked={form.is_active} onChange={(event) => setForm({ ...form, is_active: event.target.checked })} />
              Compte actif
            </label>
          )}
          {editing?.mode === 'create' && (
            <p className="rounded-lg bg-slate-50 p-3 text-xs text-slate-500">
              Le mot de passe initial est défini par la variable serveur SEKA_DEMO_PASSWORD.
            </p>
          )}
        </form>
      </Modal>

      <ConfirmDialog
        open={Boolean(pendingDelete)}
        title="Supprimer cet utilisateur ?"
        message={`Le compte « ${pendingDelete?.name || ''} » sera supprimé et ses sessions révoquées.`}
        confirmLabel="Supprimer l'utilisateur"
        onConfirm={confirmDelete}
        onCancel={() => setPendingDelete(null)}
        busy={busy}
      />
    </div>
  )
}
