import { useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, BadgeCheck, Bot, Filter, ListOrdered, Search, ShieldAlert, ShieldCheck, UserRound } from 'lucide-react'
import { Card, PageHeader } from '../components/ui'

const STEPS = [
  { icon: UserRound, title: 'Identification', tool: 'API FastAPI', text: "L'utilisateur est connu par sa session. Son rôle n'est jamais fourni par le modèle ni par la question." },
  { icon: ShieldCheck, title: 'Permissions', tool: 'Outil MCP get_user_permissions', text: 'Le serveur calcule les départements et les niveaux de confidentialité autorisés pour ce rôle.' },
  { icon: ShieldAlert, title: 'Guardrails', tool: 'Règles', text: 'Les demandes explicites de changement de rôle ou de divulgation du prompt sont refusées.' },
  { icon: Search, title: 'Recherche hybride', tool: 'ChromaDB + BM25 + RRF', text: 'Deux recherches, par vecteurs et par mots-clés, limitées aux passages autorisés, puis fusionnées.' },
  { icon: Filter, title: 'Reranking', tool: 'Reranker', text: 'Les passages sont reclassés. Si aucun n’est assez pertinent, l’assistant refuse.' },
  { icon: Bot, title: 'Génération', tool: 'Ollama', text: 'Le modèle rédige à partir des seuls passages retenus : un document interdit ne lui parvient jamais.' },
  { icon: BadgeCheck, title: 'Vérification', tool: 'Citations + audit', text: 'Les citations inventées sont retirées et la demande est inscrite au journal d’audit.' },
  { icon: ListOrdered, title: 'Réponse', tool: 'Interface', text: 'La réponse est affichée avec ses références et les passages consultés.' }
]

const RESULTS = [
  ['0,991', 'Recall@5', 'recherche hybride, 111 questions'],
  ['0 %', 'Taux de fuite', '40 cas de sécurité'],
  ['3', 'Outils MCP', 'recherche, permissions, métadonnées'],
  ['96', 'Tests automatisés', 'pytest']
]

export default function HowItWorks() {
  const [active, setActive] = useState(0)
  const step = STEPS[active]
  const Icon = step.icon

  return (
    <div>
      <PageHeader title="Comment ça marche" subtitle="Le parcours d'une question, de la connexion à la réponse. Cliquez sur une étape." />

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {STEPS.map((item, index) => (
          <button
            key={item.title}
            type="button"
            onClick={() => setActive(index)}
            className={`flex items-center gap-3 rounded-2xl border p-4 text-left transition hover:-translate-y-0.5 hover:shadow-lg ${
              index === active ? 'border-transparent bg-gradient-to-br from-blue-600 to-indigo-600 text-white shadow-lg' : 'border-slate-200 bg-white text-slate-700'
            }`}
          >
            <item.icon className="h-6 w-6 shrink-0" />
            <span>
              <span className="block text-xs opacity-70">Étape {index + 1}</span>
              <span className="block font-semibold">{item.title}</span>
            </span>
          </button>
        ))}
      </div>

      <Card className="mt-5 p-6">
        <div key={active} className="animate-rise flex flex-col gap-5 sm:flex-row sm:items-center">
          <div className="flex h-16 w-16 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br from-blue-500 to-violet-500 text-white shadow-xl">
            <Icon className="h-8 w-8" />
          </div>
          <div className="flex-1">
            <h3 className="text-xl font-bold text-navy">{step.title}</h3>
            <p className="text-xs font-semibold uppercase tracking-wide text-brand">{step.tool}</p>
            <p className="mt-2 text-sm leading-relaxed text-slate-600">{step.text}</p>
          </div>
          <button type="button" className="btn-secondary" onClick={() => setActive((active + 1) % STEPS.length)}>
            Étape suivante <ArrowRight className="h-4 w-4" />
          </button>
        </div>
      </Card>

      <div className="mt-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {RESULTS.map(([value, label, hint]) => (
          <Card key={label} className="p-5 text-center">
            <p className="bg-gradient-to-r from-blue-600 to-violet-600 bg-clip-text text-4xl font-bold text-transparent">{value}</p>
            <p className="mt-1 font-semibold text-navy">{label}</p>
            <p className="text-xs text-slate-400">{hint}</p>
          </Card>
        ))}
      </div>
      <p className="mt-3 text-xs text-slate-400">Valeurs mesurées pendant le projet et reprises du rapport ; elles ne sont pas recalculées en direct.</p>

      <div className="mt-6">
        <Link to="/assistant" className="btn-primary">
          <Bot className="h-4 w-4" /> Essayer avec l'assistant
        </Link>
      </div>
    </div>
  )
}
