import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router'
import { Alert } from '../../components/ui/Alert'
import { buttonClassNames } from '../../components/ui/buttonStyles'
import { EmptyState, ErrorState, LoadingSkeleton } from '../../components/ui/states'
import type { OrderView } from '../../lib/apiTypes'
import { describeError } from '../../lib/formatting'
import { useAuthorizedRequest } from '../auth/useAuthorizedRequest'
import { OrderCard } from './OrderCard'
import { isOrderInProgress } from './orderStatus'

const ordersQueryKey = ['orders']
const statusPollIntervalMs = 5000

export function OrdersPage() {
  const request = useAuthorizedRequest()
  const queryClient = useQueryClient()
  const ordersQuery = useQuery({
    queryKey: ordersQueryKey,
    queryFn: () => request<OrderView[]>('/api/orders'),
    refetchInterval: (query) =>
      query.state.data?.some((order) => isOrderInProgress(order.status)) ? statusPollIntervalMs : false,
  })
  const cancelMutation = useMutation({
    mutationFn: (orderId: string) =>
      request<OrderView>(`/api/orders/${encodeURIComponent(orderId)}/cancel`, { method: 'POST' }),
    onSettled: () => queryClient.invalidateQueries({ queryKey: ordersQueryKey }),
  })
  const newestOrdersFirst = [...(ordersQuery.data ?? [])].sort((first, second) => second.placed_at.localeCompare(first.placed_at))

  return (
    <div className="mx-auto flex w-full max-w-2xl flex-col gap-4">
      <h1 className="text-4xl font-extrabold">Your orders</h1>
      {cancelMutation.isError && <Alert>{describeError(cancelMutation.error)}</Alert>}
      {ordersQuery.isPending && <LoadingSkeleton label="Loading your orders" />}
      {ordersQuery.isError && <ErrorState message={describeError(ordersQuery.error)} onRetry={() => void ordersQuery.refetch()} />}
      {ordersQuery.data?.length === 0 && (
        <EmptyState title="No orders yet">
          <p>Your next meal is one message away.</p>
          <Link to="/" className={buttonClassNames()}>
            Ask Genie
          </Link>
        </EmptyState>
      )}
      {newestOrdersFirst.map((order) => (
        <OrderCard
          key={order.order_id}
          order={order}
          isCancelling={cancelMutation.isPending && cancelMutation.variables === order.order_id}
          onCancel={(orderId) => cancelMutation.mutate(orderId)}
        />
      ))}
    </div>
  )
}
