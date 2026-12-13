import { useCallback, useEffect, useState } from 'react'
import { Check, LockKeyhole, Save, ShieldCheck } from 'lucide-react'
import { Badge, Card, EmptyState, ErrorBanner, Loading, PageHeader } from '../components/ui'
import { useToast } from '../context/ToastContext'
import { adminService } from '../services/adminService'
import { extractError } from '../services/api'

const CAPABILITY_LABELS = {
  read: 'Lecture',
  upload: 'Import',
  update: 'Modification',
  delete: 'Suppression',
  manage_users: 'Gérer les utilisateurs',
  manage_permissions: 'Gérer les permissions'
}

export default function AccessControl() {
  const { show } = useToast()
  const [roles, setRoles] = useState([])
  const [capabilities, setCapabilities] = useState([])
  const [canManage, setCanManage] = useState(false)
  const [dirty, setDirty] = useState({})
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [saving, setSaving] = useState('')

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const data = await adminService.roles()
      setRoles(data.roles)
      setCapabilities(data.capabilities)
      setCanManage(data.can_manage)
      setDirty({})
    } catch (requestError) {
      setError(extractError(requestError))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  const toggle = (role, capability) => {
    setRoles((current) => current.map((item) => (
      item.role === role
        ? { ...item, capabilities: { ...item.capabilities, [capability]: !item.capabilities[capability] } }
        : item
    )))
    setDirty((current) => ({ ...current, [role]: true }))
  }

  const save = async (role) => {
    const target = roles.find((item) => item.role === role)
    if (!target) return
    setSaving(role)
    setError('')
    try {
      const response = await adminService.updateRole(role, target.capabilities)
      setRoles(response.roles)
      setDirty((current) => ({ ...current, [role]: false }))
      show(`Permissions du rôle ${target.label} mises à jour.`)
    } catch (requestError) {
      setError(extractError(requestError))
    } finally {
      setSaving('')
    }
  }

  if (loading) return <Loading label="Chargement de la matrice des rôles…" />

  return (
    <div>
      <PageHeader
        title="Contrôle des accès"
        subtitle="Matrice RBAC appliquée côté serveur à chaque recherche et récupération de passage."
      />
      <ErrorBanner message={error} onClose={() => setError('')} />

      {!canManage && (
        <div className="mb-5 flex items-start gap-3 rounded-lg border border-blue-200 bg-blue-50 p-4 text-sm text-blue-800">
          <LockKeyhole className="mt-0.5 h-4 w-4 shrink-0" />
          <span>Vous pouvez consulter la matrice, mais seul un administrateur peut modifier les permissions.</span>
        </div>
      )}

      <Card className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[980px] border-collapse">
            <thead className="bg-slate-50">
              <tr>
                <th className="table-head">Rôle</th>
                <th className="table-head">Départements</th>
                <th className="table-head">Classification max.</th>
                {capabilities.map((capability) => (
                  <th key={capability} className="table-head text-center">{CAPABILITY_LABELS[capability] || capability}</th>
                ))}
                <th className="table-head" />
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {roles.map((role) => (
                <tr key={role.role}>
                  <td className="table-cell">
                    <div className="flex items-center gap-2">
                      <ShieldCheck className="h-4 w-4 text-brand" />
                      <div>
                        <p className="font-semibold text-navy">{role.label}</p>
                        <p className="text-xs text-slate-400">{role.role}</p>
                      </div>
                    </div>
                  </td>
                  <td className="table-cell">
                    <div className="flex flex-wrap gap-1">
                      {role.allowed_departments.map((item) => <Badge key={item}>{item}</Badge>)}
                    </div>
                  </td>
                  <td className="table-cell">{role.max_confidentiality}</td>
                  {capabilities.map((capability) => (
                    <td key={capability} className="table-cell text-center">
                      <button
                        type="button"
                        disabled={!canManage}
                        onClick={() => toggle(role.role, capability)}
                        className={`inline-flex h-7 w-7 items-center justify-center rounded-lg border transition ${
                          role.capabilities[capability]
                            ? 'border-brand bg-brand text-white'
                            : 'border-slate-300 bg-white text-transparent'
                        } ${canManage ? 'hover:opacity-80' : 'cursor-not-allowed opacity-60'}`}
                        aria-label={`${CAPABILITY_LABELS[capability] || capability} pour ${role.label}`}
                      >
                        <Check className="h-4 w-4" />
                      </button>
                    </td>
                  ))}
                  <td className="table-cell text-right">
                    {canManage && (
                      <button
                        type="button"
                        onClick={() => save(role.role)}
                        disabled={!dirty[role.role] || saving === role.role}
                        className="btn-secondary px-3 py-1.5 text-xs"
                      >
                        <Save className="h-3.5 w-3.5" />
                        {saving === role.role ? 'Enregistrement…' : 'Enregistrer'}
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      {roles.length === 0 && (
        <EmptyState icon={ShieldCheck} title="Aucun rôle disponible" description="La politique de rôles n'a pas pu être chargée." />
      )}

      <p className="mt-4 text-xs leading-relaxed text-slate-500">
        Les modifications sont écrites dans la politique RBAC du serveur. Le filtrage des documents reste appliqué
        dans la recherche vectorielle et vérifié à nouveau après récupération des passages.
      </p>
    </div>
  )
}
