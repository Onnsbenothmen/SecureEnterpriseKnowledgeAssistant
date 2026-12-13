import { Navigate, useLocation } from 'react-router-dom'
import { Loading } from '../components/ui'
import { useAuth } from '../context/AuthContext'

export default function ProtectedRoute({ children }) {
  const { user, loading } = useAuth()
  const location = useLocation()

  if (loading) return <Loading label="Vérification de la session…" />
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />
  return children
}
