import { NavLink } from 'react-router-dom'
import {
  BarChart3,
  Bot,
  FileUp,
  FolderOpen,
  LayoutDashboard,
  LogOut,
  ScrollText,
  Settings,
  ShieldCheck,
  Users,
  Workflow,
  X
} from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'

const NAVIGATION = [
  { to: '/dashboard', label: 'Tableau de bord', icon: LayoutDashboard },
  { to: '/assistant', label: 'Assistant IA', icon: Bot },
  { to: '/documents', label: 'Bibliothèque', icon: FolderOpen },
  { to: '/upload', label: 'Importer des documents', icon: FileUp },
  { to: '/access', label: 'Contrôle des accès', icon: ShieldCheck },
  { to: '/users', label: 'Gestion des utilisateurs', icon: Users },
  { to: '/audit', label: "Journaux d'audit", icon: ScrollText },
  { to: '/evaluation', label: 'Évaluation', icon: BarChart3 },
  { to: '/settings', label: 'Paramètres', icon: Settings },
  { to: '/how', label: 'Comment ça marche', icon: Workflow }
]

const GROUPS = [
  { label: 'Espace de travail', items: NAVIGATION.slice(0, 4) },
  { label: 'Administration', items: NAVIGATION.slice(4, 7) },
  { label: 'Analyse', items: NAVIGATION.slice(7) }
]

export default function Sidebar({ mobileOpen, onClose }) {
  const { user, logout } = useAuth()
  const { show } = useToast()

  const handleLogout = async () => {
    try {
      await logout()
      show('Vous êtes déconnecté.')
    } catch {
      show('La déconnexion a échoué.', 'error')
    }
  }

  return (
    <>
      {mobileOpen && <div className="fixed inset-0 z-30 bg-navy/50 lg:hidden" onClick={onClose} />}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-72 flex-col bg-gradient-to-b from-slate-950 via-blue-950 to-indigo-950 text-slate-200 transition-transform duration-200 lg:translate-x-0 ${
          mobileOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex items-center justify-between border-b border-white/10 px-5 py-5">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-blue-500 to-violet-500 text-white shadow-lg shadow-blue-500/30">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <div>
              <p className="text-lg font-bold tracking-wide text-white">SEKA</p>
              <p className="text-[11px] text-slate-400">Assistant sécurisé</p>
            </div>
          </div>
          <button type="button" onClick={onClose} className="text-slate-300 lg:hidden" aria-label="Fermer le menu">
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 space-y-5 overflow-y-auto px-3 py-5">
          {GROUPS.map((group) => (
            <div key={group.label}>
              <p className="mb-2 px-3 text-[10px] font-semibold uppercase tracking-widest text-slate-500">{group.label}</p>
              <div className="space-y-1">
                {group.items.map(({ to, label, icon: Icon }) => (
                  <NavLink
                    key={to}
                    to={to}
                    onClick={onClose}
                    className={({ isActive }) =>
                      `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition ${
                        isActive ? 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white shadow-lg shadow-blue-600/30' : 'text-slate-300 hover:bg-white/10 hover:text-white'
                      }`
                    }
                  >
                    <Icon className="h-[18px] w-[18px] shrink-0" />
                    <span>{label}</span>
                  </NavLink>
                ))}
              </div>
            </div>
          ))}
        </nav>

        <div className="border-t border-white/10 p-3">
          <NavLink
            to="/settings"
            onClick={onClose}
            className="flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm text-slate-300 hover:bg-white/10"
          >
            <div className="flex h-8 w-8 items-center justify-center rounded-full bg-slate-700 text-xs font-bold text-white">
              {user?.name?.slice(0, 2).toUpperCase() || '??'}
            </div>
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-semibold text-white">{user?.name || 'Profil'}</p>
              <p className="truncate text-xs text-slate-400">{user?.role || 'Utilisateur'}</p>
            </div>
          </NavLink>
          <button
            type="button"
            onClick={handleLogout}
            className="mt-1 flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-sm text-slate-300 hover:bg-white/10 hover:text-white"
          >
            <LogOut className="h-[18px] w-[18px]" />
            <span>Déconnexion</span>
          </button>
        </div>
      </aside>
    </>
  )
}
