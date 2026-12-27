import { Link, useParams } from 'react-router'
import { Alert } from '../../components/ui/Alert'
import { Button } from '../../components/ui/Button'
import { EmptyState, ErrorState, LoadingSkeleton } from '../../components/ui/states'
import { ApiError } from '../../lib/apiClient'
import { describeError, formatRupees } from '../../lib/formatting'
import { useCartQuery, useChangeCartItem, useMenuQuery } from '../cart/cartQueries'
import { DishRow } from './DishRow'
import { RestaurantSummary } from './RestaurantCard'

export function MenuPage() {
  const { restaurantId } = useParams()
  const menuQuery = useMenuQuery(restaurantId)
  const cartQuery = useCartQuery()
  const changeItem = useChangeCartItem()
  const hasRestaurantConflict = changeItem.error instanceof ApiError && changeItem.error.code === 'CART_RESTAURANT_CONFLICT'

  function addDish(dishId: string, shouldReplaceCart = false) {
    changeItem.mutate({ dish_id: dishId, quantity: 1, set_exact_quantity: false, clear_cart_first: shouldReplaceCart })
  }

  if (menuQuery.isPending) return <LoadingSkeleton label="Loading the menu" />
  if (menuQuery.isError) {
    return <ErrorState message={describeError(menuQuery.error)} onRetry={() => void menuQuery.refetch()} />
  }
  const { restaurant, dishes } = menuQuery.data

  return (
    <div className="flex flex-col gap-4">
      <Link to="/browse" className="text-sm font-semibold text-accent-strong underline">
        ← All restaurants
      </Link>
      <h1 className="text-4xl font-extrabold">{restaurant.name}</h1>
      <RestaurantSummary restaurant={restaurant} />
      {!restaurant.is_open && <Alert tone="warning">This restaurant is closed right now.</Alert>}
      <div className="sticky top-2 z-10 flex flex-col gap-2">
        {changeItem.isError && <Alert>{describeError(changeItem.error)}</Alert>}
        {hasRestaurantConflict && changeItem.variables && (
          <Button variant="secondary" onClick={() => addDish(changeItem.variables.dish_id, true)}>
            Empty my cart and add this dish
          </Button>
        )}
        {changeItem.isSuccess && <Alert tone="success">Added to your cart.</Alert>}
        {cartQuery.data && cartQuery.data.items.length > 0 && (
          <Alert tone="warning">
            Cart total {formatRupees(cartQuery.data.total_rupees)}.{' '}
            <Link to="/" className="font-bold underline">
              Review and order with Genie
            </Link>
          </Alert>
        )}
      </div>
      {dishes.length === 0 && <EmptyState title="No dishes on this menu" />}
      <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {dishes.map((dish) => (
          <li key={dish.dish_id}>
            <DishRow dish={dish} isRestaurantOpen={restaurant.is_open} isAdding={changeItem.isPending} onAdd={(dishId) => addDish(dishId)} />
          </li>
        ))}
      </ul>
    </div>
  )
}
