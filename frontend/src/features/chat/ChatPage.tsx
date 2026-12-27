import { useEffect, useRef, useState } from 'react'
import { Button } from '../../components/ui/Button'
import { Card } from '../../components/ui/Card'
import { joinClassNames } from '../../lib/classNames'
import { formatRupees } from '../../lib/formatting'
import { useCartQuery } from '../cart/cartQueries'
import { LiveCartPanel } from '../cart/LiveCartPanel'
import { useProfileQuery } from '../profile/profileQueries'
import { useChatSession } from './chatSessionContext'
import { ChatTurnView } from './ChatTurnView'
import { Composer } from './Composer'
import { isRepeatedConfirmation } from './conversation'
import { chooseSuggestions } from './suggestions'

export function ChatPage() {
  const { turns, isReplying, sendMessage, startNewChat } = useChatSession()
  const cartQuery = useCartQuery()
  const profileQuery = useProfileQuery()
  const [isCartOpen, setIsCartOpen] = useState(false)
  const endOfConversationRef = useRef<HTMLDivElement>(null)
  const openCartButtonRef = useRef<HTMLButtonElement>(null)
  const closeCartButtonRef = useRef<HTMLButtonElement>(null)
  const firstName = profileQuery.data?.name.split(' ')[0]
  const cartItemCount = cartQuery.data?.items.reduce((count, item) => count + item.quantity, 0) ?? 0

  useEffect(() => {
    if (!isCartOpen) return
    const openButton = openCartButtonRef.current
    closeCartButtonRef.current?.focus()
    function closeOnEscape(event: KeyboardEvent) {
      if (event.key === 'Escape') setIsCartOpen(false)
    }
    window.addEventListener('keydown', closeOnEscape)
    return () => {
      window.removeEventListener('keydown', closeOnEscape)
      openButton?.focus()
    }
  }, [isCartOpen])

  useEffect(() => {
    if (turns.length > 0) endOfConversationRef.current?.scrollIntoView?.({ block: 'end' })
  }, [turns])

  return (
    <div className="grid flex-1 gap-6 lg:grid-cols-[minmax(0,1fr)_22rem]">
      <section aria-label="Chat with Genie" className="flex min-h-[70dvh] flex-col gap-4">
        {turns.length === 0 ? (
          <div className="animate-rise flex flex-1 flex-col justify-center gap-3 py-8">
            <h1 className="text-4xl font-extrabold leading-tight sm:text-6xl">
              Hungry{firstName ? `, ${firstName}` : ''}?
              <span className="block text-accent-strong">Ask Genie.</span>
            </h1>
            <p className="max-w-md text-lg text-muted">
              Say what you feel like eating. Genie only suggests dishes that are safe for you, and never orders without
              your yes.
            </p>
          </div>
        ) : (
          <>
            <div className="flex items-center justify-between">
              <h1 className="text-2xl font-extrabold">Genie</h1>
              <Button variant="ghost" size="small" onClick={startNewChat}>
                New chat
              </Button>
            </div>
            <ol aria-live="polite" aria-busy={isReplying} className="flex flex-1 flex-col gap-5">
              {turns.map((turn, turnIndex) => (
                <ChatTurnView
                  key={turn.turnId}
                  turn={turn}
                  isLatestTurn={turnIndex === turns.length - 1}
                  isRepeatConfirmation={isRepeatedConfirmation(turns, turnIndex)}
                  liveCart={cartQuery.data}
                  onAnswer={sendMessage}
                />
              ))}
            </ol>
          </>
        )}
        <div className="sticky bottom-20 z-10 flex flex-col gap-2 rounded-3xl bg-surface/90 py-2 backdrop-blur sm:bottom-2">
          <Button
            ref={openCartButtonRef}
            variant="secondary"
            className="lg:hidden"
            aria-expanded={isCartOpen}
            aria-controls="cart-region"
            onClick={() => setIsCartOpen(!isCartOpen)}
          >
            {`View cart (${cartItemCount}) · ${formatRupees(cartQuery.data?.total_rupees ?? 0)}`}
          </Button>
          <Composer isReplying={isReplying} suggestions={chooseSuggestions(cartItemCount)} onSend={sendMessage} />
        </div>
        <div ref={endOfConversationRef} className="scroll-mb-24 sm:scroll-mb-8" />
      </section>
      <aside
        id="cart-region"
        aria-labelledby="cart-heading"
        className={joinClassNames(
          'lg:static lg:block',
          isCartOpen ? 'fixed inset-x-3 bottom-3 z-40' : 'hidden',
        )}
      >
        <Card className="max-h-[80dvh] overflow-y-auto lg:sticky lg:top-4 lg:max-h-[calc(100dvh-2rem)]">
          <div className="mb-2 flex items-center justify-between gap-2">
            <h2 id="cart-heading" className="text-xl font-extrabold">
              Your cart
            </h2>
            <Button
              ref={closeCartButtonRef}
              variant="secondary"
              size="small"
              className="lg:hidden"
              onClick={() => setIsCartOpen(false)}
            >
              Close cart
            </Button>
          </div>
          <LiveCartPanel />
        </Card>
      </aside>
    </div>
  )
}
