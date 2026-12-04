import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from 'react'
import { createApiClient, type ApiClient } from '../api/client'
import type { LoginCredentials, TokenResponse, UserProfile } from './types'

type AuthSession = {
  profile: UserProfile
  api: ApiClient
}

type AuthContextValue = {
  session: AuthSession | null
  notice: string | null
  login: (credentials: LoginCredentials) => Promise<void>
  logout: () => void
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<AuthSession | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const activeRequest = useRef<AbortController | null>(null)

  const clearSession = useCallback((message: string | null) => {
    activeRequest.current?.abort()
    activeRequest.current = null
    setSession(null)
    setNotice(message)
  }, [])

  const logout = useCallback(() => clearSession(null), [clearSession])

  const login = useCallback(async (credentials: LoginCredentials) => {
    clearSession(null)
    const controller = new AbortController()
    activeRequest.current = controller
    try {
      const publicApi = createApiClient(controller.signal)
      const token = await publicApi.request<TokenResponse>('/auth/login', {
        method: 'POST',
        body: JSON.stringify(credentials),
      })
      const api = createApiClient(controller.signal, token.access_token, () => {
        if (activeRequest.current === controller) {
          clearSession('Your session has ended. Please sign in again.')
        }
      })
      const profile = await api.request<UserProfile>('/auth/me')
      if (activeRequest.current === controller && !controller.signal.aborted) {
        setSession({ profile, api })
      }
    } catch (error) {
      controller.abort()
      if (activeRequest.current === controller) activeRequest.current = null
      throw error
    }
  }, [clearSession])

  useEffect(() => () => activeRequest.current?.abort(), [])

  return (
    <AuthContext.Provider value={{ session, notice, login, logout }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth(): AuthContextValue {
  const value = useContext(AuthContext)
  if (!value) throw new Error('useAuth must be used within AuthProvider.')
  return value
}
