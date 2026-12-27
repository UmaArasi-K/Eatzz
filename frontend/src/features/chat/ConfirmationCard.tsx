import { useEffect, useState } from 'react'
import { Button } from '../../components/ui/Button'
import { Card } from '../../components/ui/Card'
import type { CartView, PreviewView } from '../../lib/apiTypes'
import { joinClassNames } from '../../lib/classNames'
import { formatDateTime, formatRupees } from '../../lib/formatting'
import { hasCartChanged } from './hasCartChanged'
import { useHasTimePassed } from './useHasTimePassed'

const repeatConfirmationDelayMs = 1000

interface ConfirmationCardProps {
  preview: PreviewView
  isAnswerable: boolean
  isRepeat?: boolean
  liveCart?: CartView
  onAnswer: (answer: 'yes' | 'no') => void
}

export function ConfirmationCard({ preview, isAnswerable, isRepeat = false, liveCart, onAnswer }: ConfirmationCardProps) {
  const { cart } = preview
  const hasExpired = useHasTimePassed(Date.parse(preview.expires_at))
  const isCartDifferent = liveCart !== undefined && hasCartChanged(cart, liveCart)
  const canAnswer = isAnswerable && !hasExpired && !isCartDifferent
  // Stops a double tap on the first card from also confirming the second one.
  const [isPausing, setIsPausing] = useState(isRepeat)
  const title = isRepeat ? 'Confirm again' : 'Place this order?'

  useEffect(() => {
    if (!isPausing) return
    const timer = window.setTimeout(() => setIsPausing(false), repeatConfirmationDelayMs)
    return () => window.clearTimeout(timer)
  }, [isPausing])

  function describeClosedReason(): string {
    if (isAnswerable && isCartDifferent) return 'Your cart changed, so this confirmation is closed. Ask Genie to order again.'
    if (isAnswerable && hasExpired) return 'This confirmation expired. Ask Genie to order again.'
    return 'This confirmation is closed.'
  }
  return (
    <Card
      role="group"
      aria-label="Order confirmation"
      className={joinClassNames('animate-rise border-2', isRepeat ? 'border-warning bg-warning-soft' : 'border-accent')}
    >
      <h3 className="text-xl font-extrabold">{title}</h3>
      {isRepeat && <p className="font-semibold text-warning">This is a large order. Please check it once more.</p>}
      <p className="text-sm text-muted">{cart.restaurant_name}</p>
      <ul className="my-3 flex flex-col gap-1">
        {cart.items.map((item) => (
          <li key={item.dish_id} className="flex justify-between gap-3 text-sm">
            <span>
              {item.quantity} × {item.name}
            </span>
            <span className="tabular-nums">{formatRupees(item.line_total_rupees)}</span>
          </li>
        ))}
      </ul>
      <p className="flex justify-between border-t border-line pt-2 text-lg font-extrabold">
        <span>Total</span>
        <span className="tabular-nums">{formatRupees(cart.total_rupees)}</span>
      </p>
      {cart.delivery_eta_minutes !== null && (
        <p className="text-sm text-muted">Arrives in about {cart.delivery_eta_minutes} min</p>
      )}
      {cart.exceeds_budget && (
        <p className="mt-2 text-sm font-semibold text-warning">Over your budget of {formatRupees(cart.budget_rupees)}.</p>
      )}
      {preview.requires_high_value_confirmation && !isRepeat && (
        <p className="mt-2 text-sm font-semibold text-warning">Large order: you will be asked to confirm again.</p>
      )}
      {canAnswer ? (
        <>
          <div className="mt-4 flex gap-3">
            <Button className="flex-1" disabled={isPausing} onClick={() => onAnswer('yes')}>
              {isRepeat ? 'Yes, confirm order' : 'Yes, place it'}
            </Button>
            <Button className="flex-1" variant="secondary" disabled={isPausing} onClick={() => onAnswer('no')}>
              No
            </Button>
          </div>
          <p className="mt-2 text-xs text-muted">This confirmation expires {formatDateTime(preview.expires_at)}.</p>
        </>
      ) : (
        <p className="mt-3 text-xs font-semibold text-muted">{describeClosedReason()}</p>
      )}
    </Card>
  )
}
