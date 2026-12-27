import { useQuery } from '@tanstack/react-query'
import { apiRequest } from '../../lib/apiClient'
import type { UserProfile } from '../../lib/apiTypes'
import { useAuthorizedRequest } from '../auth/useAuthorizedRequest'

export const profileQueryKey = ['profile'] as const

export function useProfileQuery() {
  const request = useAuthorizedRequest()
  return useQuery({ queryKey: profileQueryKey, queryFn: () => request<UserProfile>('/api/profile') })
}

export function useCitiesQuery() {
  return useQuery({
    queryKey: ['cities'],
    queryFn: () => apiRequest<string[]>('/api/cities'),
    staleTime: Infinity,
  })
}
