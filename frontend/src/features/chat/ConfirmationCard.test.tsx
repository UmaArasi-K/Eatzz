import { act, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import type { PreviewView } from '../../lib/apiTypes'
import { ConfirmationCard } from './ConfirmationCard'

const preview: PreviewView = {
  confirmation_id: 'C1',
  expires_at: new Date(Date.now() + 600_000).toISOString(),
  requires_high_value_confirmation: true,
  cart: {
    restaurant_id: 'R001',
    restaurant_name: 'Chaat Hub',
    items: [{ dish_id: 'D1', name: 'Masala Dosa', quantity: 2, unit_price_rupees: 1200, line_total_rupees: 2400 }],
    total_rupees: 2400,
    delivery_eta_minutes: 40,
    budget_rupees: 3000,
    exceeds_budget: false,
    requires_high_value_confirmation: true,
  },
}

describe('ConfirmationCard', () => {
  it('sends yes or no', async () => {
    const onAnswer = vi.fn()
    render(<ConfirmationCard preview={preview} isAnswerable onAnswer={onAnswer} />)

    await userEvent.click(screen.getByRole('button', { name: 'Yes, place it' }))
    await userEvent.click(screen.getByRole('button', { name: 'No' }))

    expect(onAnswer.mock.calls).toEqual([['yes'], ['no']])
    expect(screen.getByText(/asked to confirm again/)).toBeInTheDocument()
  })

  it('offers no buttons once closed', () => {
    render(<ConfirmationCard preview={preview} isAnswerable={false} onAnswer={vi.fn()} />)
    expect(screen.queryByRole('button')).not.toBeInTheDocument()
    expect(screen.getByText('This confirmation is closed.')).toBeInTheDocument()
  })

  it('asks again differently and holds the buttons for a second', () => {
    vi.useFakeTimers()
    render(<ConfirmationCard preview={preview} isAnswerable isRepeat onAnswer={vi.fn()} />)

    expect(screen.getByRole('heading', { name: 'Confirm again' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Yes, confirm order' })).toBeDisabled()
    act(() => vi.advanceTimersByTime(1000))
    expect(screen.getByRole('button', { name: 'Yes, confirm order' })).toBeEnabled()
    vi.useRealTimers()
  })

  it('closes when the live cart no longer matches', () => {
    const changedCart = { ...preview.cart, total_rupees: 1200, items: [{ ...preview.cart.items[0], quantity: 1 }] }
    render(<ConfirmationCard preview={preview} isAnswerable liveCart={changedCart} onAnswer={vi.fn()} />)

    expect(screen.queryByRole('button')).not.toBeInTheDocument()
    expect(screen.getByText(/Your cart changed/)).toBeInTheDocument()
  })

  it('closes at the expiry time', () => {
    vi.useFakeTimers()
    render(<ConfirmationCard preview={preview} isAnswerable liveCart={preview.cart} onAnswer={vi.fn()} />)

    expect(screen.getByRole('button', { name: 'No' })).toBeInTheDocument()
    act(() => vi.advanceTimersByTime(601_000))
    expect(screen.queryByRole('button')).not.toBeInTheDocument()
    expect(screen.getByText(/expired/)).toBeInTheDocument()
    vi.useRealTimers()
  })
})
