import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react'
import { AUTH_TOKEN_KEY, authApi, readStoredToken, type AuthTokenResponse, type ClinicianProfile } from '../api/auth'
import { ApiError } from '../api/client'

const USER_STORAGE_KEY = 'nephropulse_clinician_profile'
export const LAST_LOGIN_ID_KEY = 'nephropulse_last_login_id'

interface AuthContextValue {
  user: ClinicianProfile | null
  token: string | null
  loading: boolean
  setSession: (payload: AuthTokenResponse) => void
  logout: () => void
}

const AuthContext = createContext<AuthContextValue | null>(null)

function readStoredUser(): ClinicianProfile | null {
  try {
    const raw = window.localStorage.getItem(USER_STORAGE_KEY)
    return raw ? (JSON.parse(raw) as ClinicianProfile) : null
  } catch {
    return null
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(() => readStoredToken())
  const [user, setUser] = useState<ClinicianProfile | null>(() => readStoredUser())
  // Only block with loading screen if we have a token but no cached user profile yet.
  const [loading, setLoading] = useState<boolean>(() => Boolean(readStoredToken()) && !readStoredUser())

  const clearSession = useCallback(() => {
    setToken(null)
    setUser(null)
    try {
      window.localStorage.removeItem(AUTH_TOKEN_KEY)
      window.localStorage.removeItem(USER_STORAGE_KEY)
    } catch {
      // ignore storage errors
    }
  }, [])

  const setSession = useCallback((payload: AuthTokenResponse) => {
    setToken(payload.access_token)
    setUser(payload.clinician)
    try {
      window.localStorage.setItem(AUTH_TOKEN_KEY, payload.access_token)
      window.localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(payload.clinician))
      window.localStorage.setItem('nephropulse.nurseId', payload.clinician.clinician_id)
      window.localStorage.setItem(LAST_LOGIN_ID_KEY, payload.clinician.clinician_id)
    } catch {
      // ignore storage errors
    }
  }, [])

  useEffect(() => {
    if (!token) {
      setLoading(false)
      return
    }
    let active = true
    authApi
      .me()
      .then((profile) => {
        if (!active) return
        setUser(profile)
        try {
          window.localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(profile))
          window.localStorage.setItem('nephropulse.nurseId', profile.clinician_id)
          window.localStorage.setItem(LAST_LOGIN_ID_KEY, profile.clinician_id)
        } catch {
          // ignore
        }
      })
      .catch((err) => {
        if (!active) return
        // Only clear the session if the server explicitly rejects the token (401).
        // Never wipe login credentials on temporary Render cold starts, timeouts, or network blips.
        if (err instanceof ApiError && err.status === 401) {
          clearSession()
        }
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [token, clearSession])

  return (
    <AuthContext.Provider value={{ user, token, loading, setSession, logout: clearSession }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}
