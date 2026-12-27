import { Link } from 'react-router'
import { Alert } from '../../components/ui/Alert'
import type { CartView } from '../../lib/apiTypes'
import { formatRupees } from '../../lib/formatting'
import { ConfirmationCard } from './ConfirmationCard'
import type { ChatTurn } from './conversation'
import { ToolTrace } from './ToolTrace'

interface ChatTurnViewProps {
  turn: ChatTurn
  isLatestTurn: boolean
  isRepeatConfirmation: boolean
  liveCart?: CartView
  onAnswer: (answer: 'yes' | 'no') => void
}

function TypingIndicator() {
  return (
    <span role="status" className="inline-flex gap-1 py-1">
      <span className="sr-only">Genie is thinking</span>
      {[0, 150, 300].map((delayMs) => (
        <span key={delayMs} className="size-2 animate-bounce rounded-full bg-accent" style={{ animationDelay: `${delayMs}ms` }} />
      ))}
    </span>
  )
}

export function ChatTurnView(props: ChatTurnViewProps) {
  const { turn, isLatestTurn, isRepeatConfirmation, liveCart, onAnswer } = props
  return (
    <li className="flex flex-col gap-3">
      <p className="animate-rise max-w-[85%] self-end whitespace-pre-wrap break-words rounded-3xl rounded-br-md bg-accent px-4 py-2.5 font-medium text-accent-ink">
        <span className="sr-only">You: </span>
        {turn.userMessage}
      </p>
      <div className="flex max-w-[92%] flex-col gap-3 self-start">
        <ToolTrace toolCalls={turn.toolCalls} isStreaming={turn.isStreaming} />
        {(turn.replyText || turn.isStreaming) && (
          <div className="animate-rise whitespace-pre-wrap break-words rounded-3xl rounded-bl-md border border-line bg-raised px-4 py-2.5 shadow-soft">
            <span className="sr-only">Genie: </span>
            {turn.replyText || <TypingIndicator />}
          </div>
        )}
        {turn.confirmation && (
          <ConfirmationCard
            preview={turn.confirmation}
            isAnswerable={isLatestTurn && !turn.isStreaming}
            isRepeat={isRepeatConfirmation}
            liveCart={liveCart}
            onAnswer={onAnswer}
          />
        )}
        {turn.placedOrder && (
          <Alert tone="success">
            Order placed at {turn.placedOrder.restaurant_name} for {formatRupees(turn.placedOrder.total_rupees)}.{' '}
            <Link to="/orders" className="font-bold underline">
              Track it
            </Link>
          </Alert>
        )}
        {turn.errorMessage && <Alert>{turn.errorMessage}</Alert>}
      </div>
    </li>
  )
}
