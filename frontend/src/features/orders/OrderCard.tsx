import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { Card } from '../../components/ui/Card'
import type { OrderView } from '../../lib/apiTypes'
import { joinClassNames } from '../../lib/classNames'
import { formatDateTime, formatLabel, formatRupees } from '../../lib/formatting'
import { deliveryStages, isOrderCancellable, isOrderInProgress } from './orderStatus'

interface OrderCardProps {
  order: OrderView
  isCancelling: boolean
  onCancel: (orderId: string) => void
}

function DeliveryProgress({ order }: { order: OrderView }) {
  const reachedStageIndex = deliveryStages.indexOf(order.status)
  return (
    <ol aria-label="Delivery progress" className="my-4 grid grid-cols-5 gap-1">
      {deliveryStages.map((stage, stageIndex) => (
        <li key={stage} aria-current={stage === order.status ? 'step' : undefined} className="flex flex-col gap-1">
          <span
            className={joinClassNames(
              'h-2 rounded-full transition-colors duration-500',
              stageIndex <= reachedStageIndex ? 'bg-accent' : 'bg-sunken',
            )}
          />
          <span className={joinClassNames('text-[0.65rem] leading-tight sm:text-xs', stage === order.status ? 'font-bold' : 'text-muted')}>
            {formatLabel(stage)}
          </span>
        </li>
      ))}
    </ol>
  )
}

export function OrderCard({ order, isCancelling, onCancel }: OrderCardProps) {
  const isCancelled = order.status === 'CANCELLED'
  return (
    <Card className="animate-rise">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2 className="text-xl font-extrabold">{order.restaurant_name}</h2>
          <p className="text-xs text-muted">{formatDateTime(order.placed_at)}</p>
        </div>
        <Badge tone={isCancelled ? 'danger' : isOrderInProgress(order.status) ? 'warning' : 'success'}>
          {formatLabel(order.status)}
        </Badge>
      </div>
      {!isCancelled && <DeliveryProgress order={order} />}
      <p className="mt-2 text-sm text-muted">{order.items.map((item) => `${item.quantity} × ${item.name}`).join(', ')}</p>
      <div className="mt-3 flex items-center justify-between gap-3">
        <p className="font-bold">
          {formatRupees(order.total_rupees)}
          {isOrderInProgress(order.status) && (
            <span className="ml-2 text-sm font-normal text-muted">ETA {order.delivery_eta_minutes} min</span>
          )}
        </p>
        {isOrderCancellable(order.status) && (
          <Button variant="danger" size="small" disabled={isCancelling} onClick={() => onCancel(order.order_id)}>
            {isCancelling ? 'Cancelling…' : 'Cancel order'}
          </Button>
        )}
      </div>
    </Card>
  )
}
