import { CheckCircle2, CircleSlash, Cpu, LockKeyhole, UserRound } from 'lucide-react'
import { Card, PageHeader } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { Badge } from '../components/ui'

const CAPABILITY_LABELS = {
  read: 'Lecture des documents',
  upload: 'Import de documents',
  update: 'Modification des métadonnées',
  delete: 'Suppression de documents',
  manage_users: 'Gestion des utilisateurs',
  manage_permissions: 'Gestion des permissions'
}

export default function Settings() {
  const { user, permissions, capabilities } = useAuth()
  const apiUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000/api'

  return (
    <div>
      <PageHeader title="Paramètres" subtitle="Informations sur votre session et sur la configuration active de l'interface." />
      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="p-5">
          <div className="flex items-center gap-2">
            <UserRound className="h-5 w-5 text-brand" />
            <h3 className="font-semibold text-navy">Profil connecté</h3>
          </div>
          <dl className="mt-4 space-y-3 text-sm">
            <div className="flex justify-between border-b border-slate-100 pb-2"><span className="text-slate-500">Nom</span><span className="font-medium">{user?.name}</span></div>
            <div className="flex justify-between border-b border-slate-100 pb-2"><span className="text-slate-500">E-mail</span><span className="font-medium">{user?.email}</span></div>
            <div className="flex justify-between border-b border-slate-100 pb-2"><span className="text-slate-500">Identifiant</span><span className="font-mono text-xs">{user?.id}</span></div>
            <div className="flex justify-between border-b border-slate-100 pb-2"><span className="text-slate-500">Rôle</span><Badge tone="blue">{user?.role}</Badge></div>
            <div className="flex justify-between"><span className="text-slate-500">Département</span><span className="font-medium">{user?.department}</span></div>
          </dl>
        </Card>

        <Card className="p-5">
          <div className="flex items-center gap-2">
            <LockKeyhole className="h-5 w-5 text-brand" />
            <h3 className="font-semibold text-navy">Permissions effectives</h3>
          </div>
          <div className="mt-4 space-y-2">
            {Object.entries(CAPABILITY_LABELS).map(([key, label]) => (
              <div key={key} className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2 text-sm">
                <span className="text-slate-700">{label}</span>
                {capabilities?.[key] ? (
                  <span className="flex items-center gap-1 text-xs font-semibold text-emerald-700"><CheckCircle2 className="h-4 w-4" />Autorisé</span>
                ) : (
                  <span className="flex items-center gap-1 text-xs font-semibold text-slate-400"><CircleSlash className="h-4 w-4" />Refusé</span>
                )}
              </div>
            ))}
          </div>
        </Card>

        <Card className="p-5">
          <div className="flex items-center gap-2">
            <Cpu className="h-5 w-5 text-brand" />
            <h3 className="font-semibold text-navy">Connexion au backend</h3>
          </div>
          <dl className="mt-4 space-y-3 text-sm">
            <div className="flex justify-between border-b border-slate-100 pb-2"><span className="text-slate-500">URL de l'API</span><span className="font-mono text-xs">{apiUrl}</span></div>
            <div className="flex justify-between border-b border-slate-100 pb-2"><span className="text-slate-500">Politique RBAC</span><span className="font-medium">v{permissions?.policy_version || '—'}</span></div>
            <div className="flex justify-between border-b border-slate-100 pb-2"><span className="text-slate-500">Départements autorisés</span><span className="text-right text-xs">{permissions?.allowed_departments?.join(', ') || '—'}</span></div>
            <div className="flex justify-between"><span className="text-slate-500">Classification maximale</span><Badge tone="amber">{permissions?.max_confidentiality || '—'}</Badge></div>
          </dl>
        </Card>

        <Card className="p-5">
          <h3 className="font-semibold text-navy">Sécurité</h3>
          <p className="mt-3 text-sm leading-relaxed text-slate-600">
            L'authentification repose sur une session HTTP sécurisée côté serveur. Les droits sont vérifiés dans l'API
            avant chaque recherche vectorielle, puis à nouveau sur les passages récupérés. Le modèle de langage ne reçoit
            que des extraits autorisés.
          </p>
        </Card>
      </div>
    </div>
  )
}
