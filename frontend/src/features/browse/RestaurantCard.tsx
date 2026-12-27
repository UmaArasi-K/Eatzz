import { Link } from 'react-router'
import { Badge } from '../../components/ui/Badge'
import { Card } from '../../components/ui/Card'
import type { RestaurantView } from '../../lib/apiTypes'
import { formatRupees } from '../../lib/formatting'

export function RestaurantSummary({ restaurant }: { restaurant: RestaurantView }) {
  return (
    <div className="flex flex-wrap items-center gap-2 text-sm">
      <Badge>★ {restaurant.rating}</Badge>
      {restaurant.delivery_eta_minutes !== null && <Badge>{restaurant.delivery_eta_minutes} min</Badge>}
      <Badge tone={restaurant.is_open ? 'success' : 'danger'}>{restaurant.is_open ? 'Open' : 'Closed'}</Badge>
      <span className="text-muted">
        {restaurant.cuisine} · {restaurant.city}
      </span>
    </div>
  )
}

export function RestaurantCard({ restaurant }: { restaurant: RestaurantView }) {
  return (
    <Card className="group relative h-full transition hover:-translate-y-1 hover:border-accent">
      <h2 className="mb-2 text-xl font-extrabold">
        <Link to={`/restaurants/${encodeURIComponent(restaurant.restaurant_id)}`} className="after:absolute after:inset-0 after:rounded-3xl">
          {restaurant.name}
        </Link>
      </h2>
      <RestaurantSummary restaurant={restaurant} />
      <ul className="mt-3 flex flex-col gap-1 text-sm">
        {restaurant.matching_dishes.map((dish) => (
          <li key={dish.dish_id} className="flex justify-between gap-3">
            <span>{dish.name}</span>
            <span className="tabular-nums text-muted">{formatRupees(dish.price_rupees)}</span>
          </li>
        ))}
      </ul>
    </Card>
  )
}
