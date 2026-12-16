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
import { Badge, Card, EmptyState, ErrorBanner, Loading, StatCard } from '../components/ui'
import HomeShortcuts from '../components/HomeShortcuts'
import CorpusInsights from '../components/CorpusInsights'
import { useAuth } from '../context/AuthContext'
import { adminService } from '../services/adminService'
import { extractError } from '../services/api'

const CHART_COLORS = ['rgb(var(--blue-600))', '#CBD5E1']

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
  const coverage = stats.documents_total ? Math.round((100 * (stats.documents_accessible || 0)) / stats.documents_total) : 0

  return (
    <div>
      <div className="relative mb-6 overflow-hidden rounded-3xl bg-gradient-to-br from-slate-950 via-blue-900 to-indigo-800 p-6 text-white shadow-xl sm:p-8">
        <div className="animate-float pointer-events-none absolute -right-16 -top-20 h-64 w-64 rounded-full bg-violet-400/30 blur-3xl" />
        <div className="relative flex flex-col gap-6 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-widest text-blue-200">{new Date().toLocaleDateString('fr-FR', { weekday: 'long', day: 'numeric', month: 'long' })} · rôle {user?.role}</p>
            <h1 className="mt-2 text-3xl font-bold">{new Date().getHours() < 18 ? 'Bonjour' : 'Bonsoir'}, {user?.name?.split(' ')[0] || ''}</h1>
            <p className="mt-2 max-w-xl text-sm text-blue-100">
              Posez une question : la réponse est construite uniquement à partir des documents que vous avez le droit de lire.
            </p>
            <div className="mt-5 flex flex-wrap gap-3">
              <Link to="/assistant" className="inline-flex items-center gap-2 rounded-lg bg-white px-4 py-2.5 text-sm font-semibold text-navy shadow hover:bg-blue-50">
                <MessageSquareText className="h-4 w-4" /> Interroger l’assistant
              </Link>
              <Link to="/documents" className="inline-flex items-center gap-2 rounded-lg border border-white/30 px-4 py-2.5 text-sm font-semibold hover:bg-white/10">
                <FileText className="h-4 w-4" /> Ouvrir la bibliothèque
              </Link>
              <button type="button" onClick={load} className="inline-flex items-center gap-2 rounded-lg border border-white/30 px-3 py-2.5 text-sm hover:bg-white/10" aria-label="Actualiser">
                <RefreshCw className="h-4 w-4" />
              </button>
            </div>
          </div>
          <div className="min-w-60 rounded-2xl border border-white/15 bg-white/10 p-5 backdrop-blur">
            <p className="text-xs text-blue-200">Part du corpus accessible</p>
            <p className="mt-1 text-4xl font-bold">{coverage} %</p>
            <div className="mt-3 h-2 overflow-hidden rounded-full bg-white/20">
              <div className="h-full rounded-full bg-gradient-to-r from-emerald-300 to-cyan-300" style={{ width: `${coverage}%` }} />
            </div>
            <p className="mt-2 text-xs text-blue-200">
              {stats.documents_accessible ?? 0} documents sur {stats.documents_total ?? 0}
            </p>
          </div>
        </div>
      </div>
      <ErrorBanner message={error} onClose={() => setError('')} />

      <HomeShortcuts />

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
                  <Bar dataKey="questions" fill="rgb(var(--blue-600))" radius={[6, 6, 0, 0]} />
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

      <CorpusInsights />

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
