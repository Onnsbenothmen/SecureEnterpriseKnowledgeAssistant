import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { authService } from '../services/authService'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [permissions, setPermissions] = useState(null)
  const [capabilities, setCapabilities] = useState({})
  const [loading, setLoading] = useState(true)

  const applySession = useCallback((data) => {
    setUser(data.user)
    setPermissions(data.permissions)
    setCapabilities(data.capabilities || {})
  }, [])

  useEffect(() => {
    let active = true
    authService
      .me()
      .then((data) => {
        if (active) applySession(data)
      })
      .catch(() => {
        if (active) setUser(null)
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [applySession])

  const login = useCallback(
    async (email, password) => {
      const data = await authService.login(email, password)
      applySession(data)
      return data
    },
    [applySession]
  )

  const logout = useCallback(async () => {
    try {
      await authService.logout()
    } finally {
      setUser(null)
      setPermissions(null)
      setCapabilities({})
    }
  }, [])

  const has = useCallback((capability) => Boolean(capabilities?.[capability]), [capabilities])

  const value = useMemo(
    () => ({ user, permissions, capabilities, loading, login, logout, has, setUser }),
    [user, permissions, capabilities, loading, login, logout, has]
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth doit être utilisé dans AuthProvider')
  return context
}
