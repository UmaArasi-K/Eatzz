import { useQueryClient } from '@tanstack/react-query'
import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'
import type { AuthSession } from '../../lib/apiTypes'
import { profileQueryKey } from '../profile/profileQueries'
import { AuthContext } from './authContext'
import { clearStoredToken, readStoredToken, storeToken, tokenStorageKey } from './authStorage'

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient()
  const [token, setToken] = useState(readStoredToken)

  const signIn = useCallback(
    (session: AuthSession) => {
      queryClient.clear()
      queryClient.setQueryData(profileQueryKey, session.profile)
      storeToken(session.token)
      setToken(session.token)
    },
    [queryClient],
  )

  const signOut = useCallback(() => {
    clearStoredToken()
    setToken(null)
    queryClient.clear()
  }, [queryClient])

  useEffect(() => {
    function followOtherTabs(event: StorageEvent) {
      // A null key means another tab cleared the whole storage.
      if (event.key !== null && event.key !== tokenStorageKey) return
      const storedToken = readStoredToken()
      if (storedToken === token) return
      queryClient.clear()
      setToken(storedToken)
    }
    window.addEventListener('storage', followOtherTabs)
    return () => window.removeEventListener('storage', followOtherTabs)
  }, [token, queryClient])

  const auth = useMemo(() => ({ token, signIn, signOut }), [token, signIn, signOut])

  return <AuthContext.Provider value={auth}>{children}</AuthContext.Provider>
}
