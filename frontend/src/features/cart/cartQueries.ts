import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import type { CartView, RestaurantMenu } from '../../lib/apiTypes'
import { useAuthorizedRequest } from '../auth/useAuthorizedRequest'

export const cartQueryKey = ['cart'] as const

export interface CartItemChange {
  dish_id: string
  quantity: number
  set_exact_quantity: boolean
  clear_cart_first?: boolean
}

export function useCartQuery() {
  const request = useAuthorizedRequest()
  return useQuery({ queryKey: cartQueryKey, queryFn: () => request<CartView>('/api/cart') })
}

export function useMenuQuery(restaurantId: string | null | undefined) {
  const request = useAuthorizedRequest()
  return useQuery({
    queryKey: ['menu', restaurantId],
    queryFn: () => request<RestaurantMenu>(`/api/restaurants/${encodeURIComponent(restaurantId ?? '')}/menu`),
    enabled: Boolean(restaurantId),
  })
}

export function useChangeCartItem() {
  const request = useAuthorizedRequest()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (change: CartItemChange) => request<CartView>('/api/cart/items', { method: 'POST', body: change }),
    onSuccess: (cart) => queryClient.setQueryData(cartQueryKey, cart),
  })
}

export function useClearCart() {
  const request = useAuthorizedRequest()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => request<CartView>('/api/cart', { method: 'DELETE' }),
    onSuccess: (cart) => queryClient.setQueryData(cartQueryKey, cart),
  })
}
