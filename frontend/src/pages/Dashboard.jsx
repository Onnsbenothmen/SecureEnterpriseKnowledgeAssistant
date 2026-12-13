import { useCallback, useEffect, useState } from 'react'
import { Activity, FileCheck2, FileText, MessageSquareText, RefreshCw, Users } from 'lucide-react'
import { Link } from 'react-router-dom'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis
} from 'recharts'
import { Badge, Card, EmptyState, ErrorBanner, Loading, PageHeader, StatCard } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { adminService } from '../services/adminService'
import { extractError } from '../services/api'

const CHART_COLORS = ['#2563EB', '#CBD5E1']

function formatDate(value) {
  if (!value) return '—'
  return new Date(value).toLocaleDateString('fr-FR', { day: '2-digit', month: 'short', year: 'numeric' })
}

function formatDateTime(value) {
  if (!value) return '—'
  return new Date(value).toLocaleString('fr-FR', {
    day: '2-digit',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit'
  })
}

export default function Dashboard() {
  const { user } = useAuth()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      setData(await adminService.dashboard())
    } catch (requestError) {
      setError(extractError(requestError))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  if (loading) return <Loading label="Chargement du tableau de bord…" />

  const stats = data?.stats || {}
  const usage = data?.usage || []
  const activity = data?.activity || []
  const documents = data?.recent_documents || []

  return (
    <div>
      <PageHeader
        title={`Bonjour, ${user?.name?.split(' ')[0] || ''}`}
        subtitle="Vue d'ensemble de l'activité et des documents auxquels vous avez accès."
        actions={
          <button type="button" className="btn-secondary" onClick={load}>
            <RefreshCw className="h-4 w-4" />
            Actualiser
          </button>
        }
      />
      <ErrorBanner message={error} onClose={() => setError('')} />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard icon={FileText} label="Documents dans le système" value={stats.documents_total ?? '—'} hint="Corpus indexé" tone="navy" />
        <StatCard icon={FileCheck2} label="Documents accessibles" value={stats.documents_accessible ?? '—'} hint="Selon votre rôle" tone="green" />
        <StatCard icon={Users} label="Utilisateurs actifs" value={stats.users ?? '—'} hint="Comptes enregistrés" tone="blue" />
        <StatCard icon={MessageSquareText} label="Questions posées" value={stats.questions ?? '—'} hint="Événements journalisés" tone="amber" />
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-5">
        <Card className="p-5 lg:col-span-3">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h3 className="font-semibold text-navy">Activité des 7 derniers jours</h3>
              <p className="text-xs text-slate-500">Questions et accès bloqués, d'après le journal serveur.</p>
            </div>
            <Activity className="h-5 w-5 text-brand" />
          </div>
          {usage.length ? (
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={usage} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E2E8F0" />
                  <XAxis dataKey="day" tick={{ fontSize: 12, fill: '#64748B' }} tickLine={false} axisLine={false} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: '#64748B' }} tickLine={false} axisLine={false} />
                  <Tooltip formatter={(value, name) => [value, name === 'questions' ? 'Questions' : 'Bloqués']} />
                  <Bar dataKey="questions" fill="#2563EB" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="blocked" fill="#F59E0B" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <EmptyState icon={Activity} title="Aucune activité récente" description="Les graphiques apparaîtront après les premières questions." />
          )}
        </Card>

        <Card className="p-5 lg:col-span-2">
          <h3 className="font-semibold text-navy">Couverture documentaire</h3>
          <p className="text-xs text-slate-500">Documents visibles par votre profil.</p>
          <div className="mt-3 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={[
                    { name: 'Accessibles', value: stats.documents_accessible || 0 },
                    { name: 'Autres', value: Math.max(0, (stats.documents_total || 0) - (stats.documents_accessible || 0)) }
                  ]}
                  innerRadius={60}
                  outerRadius={90}
                  paddingAngle={3}
                  dataKey="value"
                >
                  {(stats.documents_accessible || 0) > 0 && <Cell fill={CHART_COLORS[0]} />}
                  <Cell fill={CHART_COLORS[1]} />
                </Pie>
                <Legend />
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-2">
        <Card className="overflow-hidden">
          <div className="border-b border-slate-200 px-5 py-4">
            <h3 className="font-semibold text-navy">Activité récente</h3>
          </div>
          {activity.length ? (
            <div className="divide-y divide-slate-100">
              {activity.map((item) => (
                <div key={item.id} className="flex items-start gap-3 px-5 py-3">
                  <div className={`mt-1 h-2 w-2 shrink-0 rounded-full ${item.allowed ? 'bg-emerald-500' : 'bg-red-500'}`} />
                  <div className="min-w-0 flex-1">
                    <p className="text-sm font-medium text-slate-800">{item.label}</p>
                    <p className="truncate text-xs text-slate-500">{item.detail || item.user_id}</p>
                  </div>
                  <span className="shrink-0 text-xs text-slate-400">{formatDateTime(item.created_at)}</span>
                </div>
              ))}
            </div>
          ) : (
            <EmptyState icon={Activity} title="Aucune activité" description="Les actions seront affichées ici." />
          )}
        </Card>

        <Card className="overflow-hidden">
          <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
            <h3 className="font-semibold text-navy">Derniers documents</h3>
            <Link to="/documents" className="text-sm font-semibold text-brand hover:underline">
              Voir tout
            </Link>
          </div>
          {documents.length ? (
            <div className="divide-y divide-slate-100">
              {documents.map((document) => (
                <Link key={document.id} to={`/documents/${document.id}`} className="flex items-center gap-3 px-5 py-3 hover:bg-slate-50">
                  <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-blue-50 text-brand">
                    <FileText className="h-4 w-4" />
                  </div>
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-medium text-slate-800">{document.title}</p>
                    <p className="text-xs text-slate-500">{document.category} · {formatDate(document.date)}</p>
                  </div>
                  <Badge tone={document.confidentiality === 'restricted' ? 'red' : 'slate'}>
                    {document.confidentiality}
                  </Badge>
                </Link>
              ))}
            </div>
          ) : (
            <EmptyState icon={FileText} title="Aucun document accessible" description="Importez un document pour commencer." />
          )}
        </Card>
      </div>
    </div>
  )
}
