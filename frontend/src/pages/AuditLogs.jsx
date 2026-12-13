import { useCallback, useEffect, useState } from 'react'
import { LockKeyhole, ScrollText, Search } from 'lucide-react'
import { Badge, Card, EmptyState, ErrorBanner, Field, Loading, PageHeader } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { adminService } from '../services/adminService'
import { extractError } from '../services/api'

function formatDate(value) {
  if (!value) return '—'
  return new Date(value).toLocaleString('fr-FR', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit'
  })
}

export default function AuditLogs() {
  const { user } = useAuth()
  const [data, setData] = useState({ events: [], actions: [], users: [] })
  const [filters, setFilters] = useState({ user_id: '', action: '', outcome: '', date_from: '', date_to: '' })
  const [applied, setApplied] = useState(filters)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = useCallback(async (values = applied) => {
    setLoading(true)
    setError('')
    try {
      const params = Object.fromEntries(Object.entries(values).filter(([, value]) => value))
      setData(await adminService.audit(params))
    } catch (requestError) {
      setError(extractError(requestError))
    } finally {
      setLoading(false)
    }
  }, [applied])

  useEffect(() => {
    if (user?.role === 'admin') load()
    else setLoading(false)
  }, [user, load])

  if (user?.role !== 'admin') {
    return (
      <div>
        <PageHeader title="Journaux d'audit" />
        <EmptyState icon={LockKeyhole} title="Journal réservé aux administrateurs" description="Les événements sont enregistrés côté serveur et consultables uniquement par un administrateur." />
      </div>
    )
  }

  return (
    <div>
      <PageHeader title="Journaux d'audit" subtitle="Traçabilité des connexions, recherches, accès refusés et modifications." />
      <ErrorBanner message={error} onClose={() => setError('')} />

      <Card className="mb-5 p-4">
        <div className="grid gap-3 md:grid-cols-5">
          <div className="relative md:col-span-2">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              className="input pl-10"
              placeholder="Rechercher un utilisateur…"
              value={filters.user_id}
              onChange={(event) => setFilters({ ...filters, user_id: event.target.value })}
            />
          </div>
          <Field label="Action">
            <select className="input" value={filters.action} onChange={(event) => setFilters({ ...filters, action: event.target.value })}>
              <option value="">Toutes</option>
              {data.actions.map((action) => <option key={action} value={action}>{action}</option>)}
            </select>
          </Field>
          <Field label="Résultat">
            <select className="input" value={filters.outcome} onChange={(event) => setFilters({ ...filters, outcome: event.target.value })}>
              <option value="">Tous</option>
              <option value="allowed">Autorisé</option>
              <option value="denied">Bloqué</option>
            </select>
          </Field>
          <button type="button" onClick={() => { setApplied(filters); load(filters) }} className="btn-primary self-end">
            Filtrer
          </button>
        </div>
        <div className="mt-3 grid gap-3 sm:grid-cols-2">
          <Field label="Du">
            <input type="date" className="input" value={filters.date_from} onChange={(event) => setFilters({ ...filters, date_from: event.target.value })} />
          </Field>
          <Field label="Au">
            <input type="date" className="input" value={filters.date_to} onChange={(event) => setFilters({ ...filters, date_to: event.target.value })} />
          </Field>
        </div>
      </Card>

      {loading ? (
        <Loading label="Chargement des événements…" />
      ) : data.events.length === 0 ? (
        <EmptyState icon={ScrollText} title="Aucun événement" description="Aucune activité ne correspond à ces filtres." />
      ) : (
        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full min-w-[900px] border-collapse">
              <thead className="bg-slate-50">
                <tr>
                  <th className="table-head">Date et heure</th>
                  <th className="table-head">Utilisateur</th>
                  <th className="table-head">Action</th>
                  <th className="table-head">Document / détail</th>
                  <th className="table-head">Adresse IP</th>
                  <th className="table-head">Résultat</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.events.map((event) => (
                  <tr key={event.id} className="hover:bg-slate-50/70">
                    <td className="table-cell whitespace-nowrap text-xs">{formatDate(event.created_at)}</td>
                    <td className="table-cell"><span className="font-mono text-xs">{event.user_id}</span></td>
                    <td className="table-cell"><Badge tone="blue">{event.action}</Badge></td>
                    <td className="table-cell"><span className="block max-w-[320px] truncate" title={event.document}>{event.document || '—'}</span></td>
                    <td className="table-cell font-mono text-xs">{event.ip || '—'}</td>
                    <td className="table-cell"><Badge tone={event.allowed ? 'green' : 'red'}>{event.allowed ? 'Autorisé' : 'Bloqué'}</Badge></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="border-t border-slate-200 px-4 py-3 text-xs text-slate-500">
            {data.total} événement{data.total > 1 ? 's' : ''} affiché{data.total > 1 ? 's' : ''} · journal permanent stocké dans SQLite.
          </div>
        </Card>
      )}
    </div>
  )
}
