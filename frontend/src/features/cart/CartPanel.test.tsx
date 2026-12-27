import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import type { CartView } from '../../lib/apiTypes'
import { CartPanel } from './CartPanel'

const filledCart: CartView = {
  restaurant_id: 'R001',
  restaurant_name: 'Chaat Hub',
  items: [{ dish_id: 'D1', name: 'Masala Dosa', quantity: 2, unit_price_rupees: 150, line_total_rupees: 300 }],
  total_rupees: 300,
  delivery_eta_minutes: 32,
  budget_rupees: 250,
  exceeds_budget: true,
  requires_high_value_confirmation: false,
}

function renderCart(cart: CartView, blockedReasonsByDishId: Record<string, string> = {}) {
  const onChangeQuantity = vi.fn()
  render(
    <CartPanel
      cart={cart}
      avoidedAllergens={['peanut']}
      blockedReasonsByDishId={blockedReasonsByDishId}
      isUpdating={false}
      onChangeQuantity={onChangeQuantity}
      onClear={vi.fn()}
    />,
  )
  return { onChangeQuantity }
}

describe('CartPanel', () => {
  it('shows the empty state', () => {
    renderCart({ ...filledCart, items: [] })
    expect(screen.getByText('Your cart is empty')).toBeInTheDocument()
  })

  it('shows totals, ETA and the budget warning', () => {
    renderCart(filledCart)
    expect(screen.getByText('32 min')).toBeInTheDocument()
    expect(screen.getByText('Over your budget by ₹50.')).toBeInTheDocument()
    expect(screen.getByText('Avoiding: Peanut')).toBeInTheDocument()
  })

  it('changes quantities', async () => {
    const { onChangeQuantity } = renderCart(filledCart)
    await userEvent.click(screen.getByRole('button', { name: 'Increase Masala Dosa' }))
    await userEvent.click(screen.getByRole('button', { name: 'Decrease Masala Dosa' }))
    expect(onChangeQuantity.mock.calls).toEqual([
      ['D1', 3],
      ['D1', 1],
    ])
  })

  it('warns about a dish that is unsafe for the user', () => {
    renderCart(filledCart, { D1: 'Contains peanut' })
    expect(screen.getByText('Not safe for you: Contains peanut')).toBeInTheDocument()
    expect(screen.getByRole('alert')).toHaveTextContent('Remove the unsafe dishes')
  })
})
