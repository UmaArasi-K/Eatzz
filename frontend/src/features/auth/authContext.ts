import { createContext, useContext } from 'react'
import type { AuthSession } from '../../lib/apiTypes'

export interface AuthContextValue {
  token: string | null
  signIn: (session: AuthSession) => void
  signOut: () => void
}

export const AuthContext = createContext<AuthContextValue | null>(null)

export function useAuth(): AuthContextValue {
  const auth = useContext(AuthContext)
  if (!auth) throw new Error('useAuth must be used inside AuthProvider')
  return auth
}
