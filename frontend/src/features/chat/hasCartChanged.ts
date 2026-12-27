import type { CartView } from '../../lib/apiTypes'

function describeContents(cart: CartView): string {
  const lines = cart.items.map((item) => `${item.dish_id}x${item.quantity}`).sort()
  return `${lines.join(',')}=${cart.total_rupees}`
}

export function hasCartChanged(previewedCart: CartView, liveCart: CartView): boolean {
  return describeContents(previewedCart) !== describeContents(liveCart)
}
