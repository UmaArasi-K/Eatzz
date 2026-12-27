import type { OrderStatus } from '../../lib/apiTypes'

export const deliveryStages: OrderStatus[] = ['PLACED', 'ACCEPTED', 'PREPARING', 'OUT_FOR_DELIVERY', 'DELIVERED']

export function isOrderInProgress(status: OrderStatus): boolean {
  return status !== 'DELIVERED' && status !== 'CANCELLED'
}

export function isOrderCancellable(status: OrderStatus): boolean {
  return status === 'PLACED' || status === 'ACCEPTED'
}
