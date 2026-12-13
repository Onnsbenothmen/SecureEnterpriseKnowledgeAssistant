import { useState } from 'react'
import { ArrowRight, Eye, EyeOff, LockKeyhole, ShieldCheck } from 'lucide-react'
import { Navigate, useLocation, useNavigate } from 'react-router-dom'
import { ErrorBanner, Field } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { extractError } from '../services/api'

export default function Login() {
  const { user, login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [visible, setVisible] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  if (user) return <Navigate to="/dashboard" replace />

  const submit = async (event) => {
    event.preventDefault()
    setError('')
    setBusy(true)
    try {
      await login(email, password)
      navigate(location.state?.from || '/dashboard', { replace: true })
    } catch (requestError) {
      setError(extractError(requestError))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="flex min-h-screen bg-canvas">
      <div className="hidden w-1/2 flex-col justify-between bg-navy p-12 text-white lg:flex">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-brand text-xl font-bold">S</div>
          <div>
            <p className="text-xl font-bold tracking-wide">SEKA</p>
            <p className="text-xs text-slate-400">Secure Enterprise Knowledge Assistant</p>
          </div>
        </div>
        <div className="max-w-lg">
          <ShieldCheck className="mb-6 h-12 w-12 text-blue-300" />
          <h1 className="text-4xl font-bold leading-tight">Vos documents internes, avec les bons accès.</h1>
          <p className="mt-5 text-base leading-relaxed text-slate-300">
            Posez vos questions à un assistant qui consulte uniquement les documents autorisés pour votre profil.
            Chaque réponse est accompagnée de ses sources et de passages vérifiables.
          </p>
        </div>
        <p className="text-xs text-slate-500">Environnement sécurisé · Authentification requise</p>
      </div>

      <div className="flex w-full items-center justify-center px-4 py-10 lg:w-1/2">
        <div className="w-full max-w-md">
          <div className="mb-8 flex items-center gap-3 lg:hidden">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand text-lg font-bold text-white">S</div>
            <div>
              <p className="text-lg font-bold text-navy">SEKA</p>
              <p className="text-xs text-slate-500">Assistant documentaire sécurisé</p>
            </div>
          </div>
          <div className="card p-7 sm:p-9">
            <h2 className="text-2xl font-bold text-navy">Connexion</h2>
            <p className="mt-2 text-sm text-slate-500">Accédez à votre espace de travail sécurisé.</p>

            <form onSubmit={submit} className="mt-7 space-y-5">
              <ErrorBanner message={error} onClose={() => setError('')} />
              <Field label="Adresse e-mail">
                <input
                  type="email"
                  className="input"
                  placeholder="prenom.nom@entreprise.example"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  autoComplete="email"
                  required
                />
              </Field>
              <Field label="Mot de passe">
                <div className="relative">
                  <input
                    type={visible ? 'text' : 'password'}
                    className="input pr-12"
                    placeholder="Votre mot de passe"
                    value={password}
                    onChange={(event) => setPassword(event.target.value)}
                    autoComplete="current-password"
                    required
                  />
                  <button
                    type="button"
                    onClick={() => setVisible((current) => !current)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-700"
                    aria-label={visible ? 'Masquer le mot de passe' : 'Afficher le mot de passe'}
                  >
                    {visible ? <EyeOff className="h-5 w-5" /> : <Eye className="h-5 w-5" />}
                  </button>
                </div>
              </Field>
              <button type="submit" className="btn-primary w-full" disabled={busy}>
                {busy ? 'Connexion en cours…' : 'Se connecter'}
                {!busy && <ArrowRight className="h-4 w-4" />}
              </button>
            </form>

            <div className="mt-6 flex items-start gap-2 rounded-lg bg-slate-50 p-3 text-xs leading-relaxed text-slate-500">
              <LockKeyhole className="mt-0.5 h-4 w-4 shrink-0" />
              <span>Les droits d'accès sont appliqués côté serveur avant toute recherche documentaire.</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
