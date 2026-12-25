import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'

const AuthContext = createContext(null)

function isExpired(token) {
  try {
    const { exp } = JSON.parse(atob(token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/')))
    return !exp || exp * 1000 < Date.now()
  } catch {
    return true
  }
}

function loadSession() {
  try {
    const s = JSON.parse(localStorage.getItem('session'))
    return s?.token && !isExpired(s.token) ? s : null
  } catch {
    return null
  }
}

export function AuthProvider({ children }) {
  const [session, setSession] = useState(loadSession)

  const signIn = useCallback((data) => {
    localStorage.setItem('session', JSON.stringify(data))
    setSession(data)
  }, [])
  const signOut = useCallback(() => {
    localStorage.removeItem('session')
    setSession(null)
  }, [])

  useEffect(() => {
    window.addEventListener('session-expired', signOut)
    return () => window.removeEventListener('session-expired', signOut)
  }, [signOut])

  const value = useMemo(() => ({ user: session?.user ?? null, signIn, signOut }), [session, signIn, signOut])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export const useAuth = () => useContext(AuthContext)
