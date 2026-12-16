import { useEffect, useState } from 'react'
import { documentService } from '../services/documentService'
import { Card } from './ui'

const COLORS = { public: 'bg-emerald-500', internal: 'bg-blue-500', confidential: 'bg-amber-500', restricted: 'bg-red-500' }

function Bars({ title, rows, field }) {
  const counts = rows.reduce((all, row) => ({ ...all, [row[field]]: (all[row[field]] || 0) + 1 }), {})
  const max = Math.max(1, ...Object.values(counts))
  return (
    <Card className="p-5">
      <h3 className="font-semibold text-navy">{title}</h3>
      <p className="text-xs text-slate-500">Parmi les documents visibles par votre profil.</p>
      <div className="mt-4 space-y-3">
        {Object.entries(counts)
          .sort((a, b) => b[1] - a[1])
          .map(([name, count]) => (
            <div key={name}>
              <div className="mb-1 flex justify-between text-xs font-medium text-slate-600">
                <span>{name}</span>
                <span>{count}</span>
              </div>
              <div className="h-2.5 overflow-hidden rounded-full bg-slate-100">
                <div className={`h-full rounded-full ${COLORS[name] || 'bg-gradient-to-r from-blue-500 to-violet-500'}`} style={{ width: `${(100 * count) / max}%` }} />
              </div>
            </div>
          ))}
      </div>
    </Card>
  )
}

export default function CorpusInsights() {
  const [rows, setRows] = useState([])
  useEffect(() => {
    documentService.list().then(setRows).catch(() => setRows([]))
  }, [])
  if (!rows.length) return null
  return (
    <div className="mt-6 grid gap-6 lg:grid-cols-2">
      <Bars title="Répartition par département" rows={rows} field="department" />
      <Bars title="Niveaux de confidentialité" rows={rows} field="confidentiality" />
    </div>
  )
}
