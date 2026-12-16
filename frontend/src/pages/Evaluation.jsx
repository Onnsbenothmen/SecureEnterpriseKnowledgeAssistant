import { useCallback, useEffect, useState } from 'react'
import { Activity, BarChart3, Clock3, Play, RefreshCw, ShieldCheck, Target } from 'lucide-react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis
} from 'recharts'
import { Badge, Card, EmptyState, ErrorBanner, Loading, PageHeader, StatCard } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { adminService } from '../services/adminService'
import { extractError } from '../services/api'

function percent(value) {
  if (value == null) return '—'
  return `${(Number(value) * 100).toFixed(1)} %`
}

function score(value) {
  if (value == null) return '—'
  return Number(value).toFixed(3)
}

function latency(data) {
  const backends = data?.benchmark?.backends || {}
  const values = Object.values(backends)
    .map((item) => item?.mock_reranker?.mean_query_ms)
    .filter((value) => typeof value === 'number')
  if (!values.length) return '—'
  return `${Math.round(values.reduce((sum, value) => sum + value, 0) / values.length)} ms`
}

function formatDate(value) {
  if (!value) return '—'
  return new Date(value).toLocaleString('fr-FR', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' })
}

export default function Evaluation() {
  const { user } = useAuth()
  const { show } = useToast()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const load = useCallback(async () => {
    try {
      setData(await adminService.evaluation())
    } catch (requestError) {
      setError(extractError(requestError))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  useEffect(() => {
    if (!data?.running) return undefined
    const timer = window.setInterval(async () => {
      try {
        const fresh = await adminService.evaluation()
        setData(fresh)
        if (!fresh.running) {
          show('Évaluation terminée.')
          window.clearInterval(timer)
        }
      } catch (requestError) {
        setError(extractError(requestError))
        window.clearInterval(timer)
      }
    }, 3000)
    return () => window.clearInterval(timer)
  }, [data?.running, show])

  const run = async () => {
    setBusy(true)
    setError('')
    try {
      await adminService.runEvaluation()
      show("L'évaluation réelle a été lancée sur le serveur.")
      await load()
    } catch (requestError) {
      setError(extractError(requestError))
    } finally {
      setBusy(false)
    }
  }

  if (loading) return <Loading label="Chargement des métriques…" />

  const metrics = data?.data
  const retrieval = metrics?.retrieval || {}
  const generation = metrics?.generation || {}
  const security = metrics?.security || {}
  const chartData = [
    {
      name: 'Sans reranker',
      recall: retrieval.without_reranker?.recall_at_10 ?? 0,
      mrr: retrieval.without_reranker?.mrr_at_10 ?? 0,
      ndcg: retrieval.without_reranker?.ndcg_at_10 ?? 0
    },
    {
      name: 'Avec reranker',
      recall: retrieval.mock_reranker?.recall_at_10 ?? 0,
      mrr: retrieval.mock_reranker?.mrr_at_10 ?? 0,
      ndcg: retrieval.mock_reranker?.ndcg_at_10 ?? 0
    }
  ]

  return (
    <div>
      <PageHeader
        title="Évaluation & benchmarking"
        subtitle="Métriques calculées par le backend sur les jeux de questions et de sécurité."
        actions={
          <>
            <button type="button" onClick={load} className="btn-secondary"><RefreshCw className="h-4 w-4" />Actualiser</button>
            {user?.role === 'admin' && (
              <button type="button" onClick={run} disabled={busy || data?.running} className="btn-primary">
                {busy || data?.running ? <Activity className="h-4 w-4 animate-pulse" /> : <Play className="h-4 w-4" />}
                {data?.running ? 'Évaluation en cours…' : 'Lancer une évaluation'}
              </button>
            )}
          </>
        }
      />
      <ErrorBanner message={error} onClose={() => setError('')} />

      {!metrics ? (
        <EmptyState
          icon={BarChart3}
          title="Aucune évaluation disponible"
          description={data?.message || "Lancez une évaluation pour obtenir des métriques réelles."}
          action={user?.role === 'admin' ? <button type="button" onClick={run} className="btn-primary" disabled={busy}>Lancer une évaluation</button> : null}
        />
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
            <StatCard icon={Target} label="Recall@10" value={score(retrieval.mock_reranker?.recall_at_10)} hint="Avec reranker" />
            <StatCard icon={Target} label="MRR@10" value={score(retrieval.mock_reranker?.mrr_at_10)} hint="Avec reranker" tone="navy" />
            <StatCard icon={ShieldCheck} label="Faithfulness" value={percent(generation.groundedness)} hint="Réponses fondées sur les sources" tone="green" />
            <StatCard icon={Target} label="Answer Relevancy" value={percent(generation.answer_relevance_heuristic)} hint="Heuristique de pertinence" tone="amber" />
            <StatCard icon={Clock3} label="Latence moyenne" value={latency(data)} hint="Par requête, d'après le benchmark" tone="navy" />
          </div>

          <div className="mt-6 grid gap-6 lg:grid-cols-5">
            <Card className="p-5 lg:col-span-3">
              <h3 className="font-semibold text-navy">Comparaison de la recherche</h3>
              <p className="text-xs text-slate-500">Résultats mesurés sur le même jeu de questions.</p>
              <div className="mt-4 h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E2E8F0" />
                    <XAxis dataKey="name" tick={{ fontSize: 12, fill: '#64748B' }} tickLine={false} axisLine={false} />
                    <YAxis domain={[0, 1]} tick={{ fontSize: 12, fill: '#64748B' }} tickLine={false} axisLine={false} />
                    <Tooltip formatter={(value) => Number(value).toFixed(3)} />
                    <Legend />
                    <Bar dataKey="recall" name="Recall@10" fill="rgb(var(--blue-600))" radius={[6, 6, 0, 0]} />
                    <Bar dataKey="mrr" name="MRR@10" fill="#16A34A" radius={[6, 6, 0, 0]} />
                    <Bar dataKey="ndcg" name="nDCG@10" fill="#F59E0B" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>

            <Card className="p-5 lg:col-span-2">
              <h3 className="font-semibold text-navy">Sécurité et qualité</h3>
              <div className="mt-4 space-y-3 text-sm">
                <div className="flex justify-between border-b border-slate-100 py-2"><span className="text-slate-500">Taux de fuite</span><Badge tone={security.leakage_rate ? 'red' : 'green'}>{percent(security.leakage_rate)}</Badge></div>
                <div className="flex justify-between border-b border-slate-100 py-2"><span className="text-slate-500">Refus corrects</span><span className="font-medium">{percent(security.correct_refusal_rate)}</span></div>
                <div className="flex justify-between border-b border-slate-100 py-2"><span className="text-slate-500">Faux refus</span><span className="font-medium">{percent(security.false_refusal_rate)}</span></div>
                <div className="flex justify-between border-b border-slate-100 py-2"><span className="text-slate-500">Citations correctes</span><span className="font-medium">{percent(generation.citation_correctness)}</span></div>
                <div className="flex justify-between py-2"><span className="text-slate-500">Tests de sécurité</span><span className="font-medium">{security.tests ?? '—'}</span></div>
              </div>
            </Card>
          </div>

          <Card className="mt-6 overflow-hidden">
            <div className="border-b border-slate-200 px-5 py-4">
              <h3 className="font-semibold text-navy">Historique des évaluations</h3>
            </div>
            {data.history?.length ? (
              <div className="overflow-x-auto">
                <table className="w-full min-w-[700px] border-collapse">
                  <thead className="bg-slate-50">
                    <tr>
                      <th className="table-head">Date</th>
                      <th className="table-head">Recall@10</th>
                      <th className="table-head">MRR@10</th>
                      <th className="table-head">nDCG@10</th>
                      <th className="table-head">Fuite</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {data.history.map((entry, index) => (
                      <tr key={`${entry.created_at}-${index}`}>
                        <td className="table-cell">{formatDate(entry.created_at)}</td>
                        <td className="table-cell">{score(entry.recall_at_10)}</td>
                        <td className="table-cell">{score(entry.mrr_at_10)}</td>
                        <td className="table-cell">{score(entry.ndcg_at_10)}</td>
                        <td className="table-cell">{percent(entry.leakage_rate)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <EmptyState icon={BarChart3} title="Aucun historique" description="Chaque évaluation lancée depuis cette interface sera ajoutée ici." />
            )}
          </Card>
        </>
      )}
    </div>
  )
}
