import { Link } from 'react-router-dom'
import { ArrowRight, Bot, FileUp, FolderOpen, Workflow } from 'lucide-react'
import { useAuth } from '../context/AuthContext'

const TILES = [
  { to: '/assistant', title: 'Assistant IA', text: 'Poser une question avec sources', icon: Bot, color: 'from-blue-500 to-indigo-600' },
  { to: '/documents', title: 'Bibliothèque', text: 'Parcourir les documents autorisés', icon: FolderOpen, color: 'from-emerald-500 to-teal-600' },
  { to: '/upload', title: 'Importer', text: 'Ajouter et classer un document', icon: FileUp, color: 'from-amber-500 to-orange-600', permission: 'upload' },
  { to: '/how', title: 'Comment ça marche', text: 'Voir le pipeline sécurisé', icon: Workflow, color: 'from-fuchsia-500 to-purple-600' }
]

const QUESTIONS = [
  'Quel client VPN faut-il utiliser ?',
  'Quelle est la politique de congés actuelle ?',
  'Quelle est la grille des salaires pour le niveau L4 ?'
]

export default function HomeShortcuts() {
  const { has } = useAuth()
  return (
    <div className="mb-6">
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {TILES.filter((tile) => !tile.permission || has(tile.permission)).map((tile) => (
          <Link key={tile.to} to={tile.to} className={`group animate-rise relative overflow-hidden rounded-2xl bg-gradient-to-br ${tile.color} p-5 text-white shadow-lg transition hover:-translate-y-1 hover:shadow-2xl`}>
            <tile.icon className="absolute -bottom-3 -right-3 h-24 w-24 opacity-15 transition group-hover:scale-110" />
            <tile.icon className="h-7 w-7" />
            <p className="mt-4 flex items-center gap-2 font-bold">
              {tile.title} <ArrowRight className="h-4 w-4 transition group-hover:translate-x-1" />
            </p>
            <p className="text-xs text-white/85">{tile.text}</p>
          </Link>
        ))}
      </div>
      <div className="mt-4 flex flex-wrap items-center gap-2">
        <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">Essayez :</span>
        {QUESTIONS.map((question) => (
          <Link key={question} to="/assistant" state={{ question }} className="rounded-full border border-blue-200 bg-blue-50 px-3.5 py-1.5 text-xs font-medium text-blue-800 transition hover:bg-blue-100">
            {question}
          </Link>
        ))}
      </div>
    </div>
  )
}
