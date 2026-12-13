import axios from 'axios'

const baseURL = import.meta.env.VITE_API_URL || '/api'

const api = axios.create({
  baseURL,
  withCredentials: true,
  headers: { 'Content-Type': 'application/json' }
})

export function extractError(error) {
  const detail = error?.response?.data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) return detail.map((item) => item.msg || 'Erreur de validation').join(', ')
  if (error?.response?.status === 401) return 'Votre session a expiré, veuillez vous reconnecter.'
  if (error?.response?.status === 403) return "Vous n'avez pas les droits nécessaires pour cette action."
  return error?.message || 'Une erreur inattendue est survenue.'
}

export default api
