import { Alert } from '../../components/ui/Alert'
import { ErrorState, LoadingSkeleton } from '../../components/ui/states'
import type { DishView } from '../../lib/apiTypes'
import { describeError } from '../../lib/formatting'
import { useProfileQuery } from '../profile/profileQueries'
import { CartPanel } from './CartPanel'
import { useCartQuery, useChangeCartItem, useClearCart, useMenuQuery } from './cartQueries'

function mapBlockedReasonsByDishId(dishes: DishView[]): Record<string, string> {
  return Object.fromEntries(dishes.flatMap((dish) => (dish.blocked_reason ? [[dish.dish_id, dish.blocked_reason]] : [])))
}

export function LiveCartPanel() {
  const cartQuery = useCartQuery()
  const profileQuery = useProfileQuery()
  const menuQuery = useMenuQuery(cartQuery.data?.restaurant_id)
  const changeItem = useChangeCartItem()
  const clearCart = useClearCart()
  const updateError = changeItem.error ?? clearCart.error

  if (cartQuery.isPending) return <LoadingSkeleton label="Loading your cart" rows={2} />
  if (cartQuery.isError) {
    return <ErrorState message={describeError(cartQuery.error)} onRetry={() => void cartQuery.refetch()} />
  }

  return (
    <div className="flex flex-col gap-3">
      {updateError && <Alert>{describeError(updateError)}</Alert>}
      <CartPanel
        cart={cartQuery.data}
        avoidedAllergens={profileQuery.data?.allergens ?? []}
        blockedReasonsByDishId={mapBlockedReasonsByDishId(menuQuery.data?.dishes ?? [])}
        isUpdating={changeItem.isPending || clearCart.isPending}
        onChangeQuantity={(dishId, quantity) =>
          changeItem.mutate({ dish_id: dishId, quantity, set_exact_quantity: true })
        }
        onClear={() => clearCart.mutate()}
      />
    </div>
  )
}
