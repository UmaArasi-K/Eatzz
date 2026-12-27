import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { Card } from '../../components/ui/Card'
import type { DishView } from '../../lib/apiTypes'
import { joinClassNames } from '../../lib/classNames'
import { formatLabel, formatRupees } from '../../lib/formatting'

interface DishRowProps {
  dish: DishView
  isRestaurantOpen: boolean
  isAdding: boolean
  onAdd: (dishId: string) => void
}

export function DishRow({ dish, isRestaurantOpen, isAdding, onAdd }: DishRowProps) {
  const isBlocked = dish.blocked_reason !== null
  return (
    <Card className={joinClassNames('flex h-full flex-col gap-2', isBlocked && 'border-dashed bg-sunken shadow-none')}>
      <div className="flex justify-between gap-3">
        <h2 className="text-lg font-bold">{dish.name}</h2>
        <p className="font-bold tabular-nums">{formatRupees(dish.price_rupees)}</p>
      </div>
      <div className="flex flex-wrap gap-1.5">
        <Badge tone={dish.veg_type === 'veg' ? 'success' : 'neutral'}>{formatLabel(dish.veg_type)}</Badge>
        {dish.jain_friendly && <Badge tone="success">Jain</Badge>}
        <Badge>★ {dish.rating}</Badge>
        <Badge>Spice {dish.spice_level}</Badge>
        <Badge>{dish.prep_minutes} min prep</Badge>
      </div>
      {dish.allergens.length > 0 && <p className="text-xs text-muted">Contains {dish.allergens.map(formatLabel).join(', ')}</p>}
      <div className="mt-auto pt-2">
        {isBlocked ? (
          <p className="text-sm font-semibold text-danger">Blocked: {dish.blocked_reason}</p>
        ) : (
          <Button size="small" disabled={!isRestaurantOpen || isAdding} onClick={() => onAdd(dish.dish_id)} aria-label={`Add ${dish.name} to cart`}>
            Add to cart
          </Button>
        )}
      </div>
    </Card>
  )
}
