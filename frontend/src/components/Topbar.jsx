import { Menu, ShieldCheck } from 'lucide-react'
import { useLocation } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { Badge } from './ui'

const TITLES = {
  '/dashboard': 'Tableau de bord',
  '/assistant': 'Assistant IA',
  '/documents': 'Bibliothèque documentaire',
  '/upload': 'Importer des documents',
  '/access': 'Contrôle des accès',
  '/users': 'Gestion des utilisateurs',
  '/audit': "Journaux d'audit",
  '/evaluation': 'Évaluation & benchmarking',
  '/settings': 'Paramètres',
  '/how': 'Comment ça marche'
}

function titleFor(pathname) {
  if (TITLES[pathname]) return TITLES[pathname]
  if (pathname.startsWith('/documents/')) return 'Détail du document'
  return 'SEKA'
}

export default function Topbar({ onMenu }) {
  const { pathname } = useLocation()
  const { user, permissions } = useAuth()

  return (
    <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-slate-200 bg-white/80 px-4 backdrop-blur-md sm:px-6">
      <div className="flex items-center gap-3">
        <button type="button" onClick={onMenu} className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden" aria-label="Ouvrir le menu">
          <Menu className="h-5 w-5" />
        </button>
        <div>
          <p className="text-xs font-medium uppercase tracking-wide text-slate-400">SEKA</p>
          <h2 className="text-sm font-semibold text-navy sm:text-base">{titleFor(pathname)}</h2>
        </div>
      </div>
      <div className="flex items-center gap-3">
        <Badge tone="blue">
          <ShieldCheck className="mr-1 h-3.5 w-3.5" />
          {permissions?.max_confidentiality || 'sécurisé'}
        </Badge>
        <div className="hidden text-right sm:block">
          <p className="text-sm font-semibold text-navy">{user?.name || 'Utilisateur'}</p>
          <p className="text-xs text-slate-500">{user?.department || ''}</p>
        </div>
        <div className="flex h-9 w-9 items-center justify-center rounded-full bg-gradient-to-br from-blue-500 to-violet-500 text-xs font-bold text-white ring-2 ring-white">
          {user?.name?.split(' ').map((part) => part[0]).join('').slice(0, 2) || '?'}
        </div>
      </div>
    </header>
  )
}
