import { Alert } from '../../components/ui/Alert'
import { Button } from '../../components/ui/Button'
import type { CartItem, CartView } from '../../lib/apiTypes'
import { formatLabel, formatRupees } from '../../lib/formatting'

const maximumQuantity = 50

interface CartPanelProps {
  cart: CartView
  avoidedAllergens: string[]
  blockedReasonsByDishId: Record<string, string>
  isUpdating: boolean
  onChangeQuantity: (dishId: string, quantity: number) => void
  onClear: () => void
}

interface CartLineProps {
  item: CartItem
  blockedReason?: string
  isUpdating: boolean
  onChangeQuantity: (dishId: string, quantity: number) => void
}

function CartLine({ item, blockedReason, isUpdating, onChangeQuantity }: CartLineProps) {
  const stepperClassNames = 'size-9 rounded-full font-bold hover:bg-raised disabled:opacity-40'
  return (
    <li className="animate-rise py-3">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="font-semibold">{item.name}</p>
          <p className="text-xs text-muted">{formatRupees(item.unit_price_rupees)} each</p>
        </div>
        <p className="font-semibold tabular-nums">{formatRupees(item.line_total_rupees)}</p>
      </div>
      <div className="mt-2 inline-flex items-center gap-1 rounded-full bg-sunken p-1">
        <button
          type="button"
          className={stepperClassNames}
          disabled={isUpdating}
          aria-label={item.quantity === 1 ? `Remove ${item.name}` : `Decrease ${item.name}`}
          onClick={() => onChangeQuantity(item.dish_id, item.quantity - 1)}
        >
          −
        </button>
        <span className="min-w-8 text-center text-sm font-bold tabular-nums">
          <span className="sr-only">Quantity </span>
          {item.quantity}
        </span>
        <button
          type="button"
          className={stepperClassNames}
          disabled={isUpdating || item.quantity >= maximumQuantity}
          aria-label={`Increase ${item.name}`}
          onClick={() => onChangeQuantity(item.dish_id, item.quantity + 1)}
        >
          +
        </button>
      </div>
      {blockedReason && (
        <p className="mt-2 rounded-xl bg-danger-soft px-3 py-2 text-xs font-semibold text-danger">
          Not safe for you: {blockedReason}
        </p>
      )}
    </li>
  )
}

export function CartPanel(props: CartPanelProps) {
  const { cart, avoidedAllergens, blockedReasonsByDishId, isUpdating, onChangeQuantity, onClear } = props

  if (cart.items.length === 0) {
    return (
      <div className="py-6 text-center">
        <p className="text-4xl" aria-hidden="true">
          🛒
        </p>
        <p className="mt-2 font-semibold">Your cart is empty</p>
        <p className="text-sm text-muted">Ask Genie for something tasty, or browse the menus.</p>
      </div>
    )
  }

  const hasBlockedItem = cart.items.some((item) => blockedReasonsByDishId[item.dish_id])

  return (
    <div className="flex flex-col gap-3">
      <p className="text-sm text-muted">From {cart.restaurant_name}</p>
      <ul className="divide-y divide-line">
        {cart.items.map((item) => (
          <CartLine
            key={item.dish_id}
            item={item}
            blockedReason={blockedReasonsByDishId[item.dish_id]}
            isUpdating={isUpdating}
            onChangeQuantity={onChangeQuantity}
          />
        ))}
      </ul>
      <dl className="flex flex-col gap-1 border-t border-line pt-3">
        <div className="flex justify-between text-xl font-extrabold">
          <dt>Total</dt>
          <dd className="tabular-nums">{formatRupees(cart.total_rupees)}</dd>
        </div>
        <div className="flex justify-between text-sm text-muted">
          <dt>Delivery ETA</dt>
          <dd>{cart.delivery_eta_minutes === null ? 'Not available' : `${cart.delivery_eta_minutes} min`}</dd>
        </div>
        <div className="flex justify-between text-sm text-muted">
          <dt>Budget</dt>
          <dd>{formatRupees(cart.budget_rupees)}</dd>
        </div>
      </dl>
      {cart.exceeds_budget && (
        <Alert tone="warning">Over your budget by {formatRupees(cart.total_rupees - cart.budget_rupees)}.</Alert>
      )}
      {cart.requires_high_value_confirmation && (
        <Alert tone="warning">Large order: Genie will ask you to confirm twice.</Alert>
      )}
      {hasBlockedItem && <Alert>Remove the unsafe dishes before ordering.</Alert>}
      {avoidedAllergens.length > 0 && !hasBlockedItem && (
        <p className="text-xs text-muted">Avoiding: {avoidedAllergens.map(formatLabel).join(', ')}</p>
      )}
      <Button variant="ghost" size="small" disabled={isUpdating} onClick={onClear}>
        Clear cart
      </Button>
    </div>
  )
}
