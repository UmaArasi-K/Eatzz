import { useCallback } from 'react'
import { ApiError, apiRequest, type ApiRequestOptions } from '../../lib/apiClient'
import { useAuth } from './authContext'

/** Sends a request with the signed-in user's token and signs out when the token is rejected. */
export function useAuthorizedRequest() {
  const { token, signOut } = useAuth()
  return useCallback(
    async <ResponseBody>(path: string, options: ApiRequestOptions = {}) => {
      try {
        return await apiRequest<ResponseBody>(path, { ...options, token })
      } catch (error) {
        if (error instanceof ApiError && error.status === 401) signOut()
        throw error
      }
    },
    [token, signOut],
  )
}
