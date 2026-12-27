import { useQueryClient } from '@tanstack/react-query'
import { useCallback, useEffect, useMemo, useReducer, useRef, useState, type ReactNode } from 'react'
import { ApiError } from '../../lib/apiClient'
import { describeError } from '../../lib/formatting'
import { useAuth } from '../auth/authContext'
import { cartQueryKey } from '../cart/cartQueries'
import { ChatSessionContext } from './chatSessionContext'
import { conversationReducer } from './conversation'
import { streamChat } from './streamChat'

function createIdentifier(): string {
  return globalThis.crypto?.randomUUID?.() ?? `${Date.now()}-${Math.random().toString(36).slice(2)}`
}

/** Holds the conversation above the pages so it survives navigation. */
export function ChatSessionProvider({ children }: { children: ReactNode }) {
  const { token, signOut } = useAuth()
  const queryClient = useQueryClient()
  const [turns, dispatch] = useReducer(conversationReducer, [])
  const [isReplying, setIsReplying] = useState(false)
  const threadIdRef = useRef(createIdentifier())
  const activeRequestRef = useRef<AbortController | null>(null)

  useEffect(() => () => activeRequestRef.current?.abort(), [])

  const sendMessage = useCallback(
    (message: string) => {
      const userMessage = message.trim()
      if (!token || !userMessage || activeRequestRef.current) return
      const turnId = createIdentifier()
      const requestController = new AbortController()
      activeRequestRef.current = requestController
      setIsReplying(true)
      dispatch({ type: 'turn_started', turnId, userMessage })

      void streamChat({
        token,
        threadId: threadIdRef.current,
        message: userMessage,
        signal: requestController.signal,
        onEvent: (event) => {
          if (event.type === 'cart') queryClient.setQueryData(cartQueryKey, event.data)
          if (event.type === 'order_placed') {
            void queryClient.invalidateQueries({ queryKey: cartQueryKey })
            void queryClient.invalidateQueries({ queryKey: ['orders'] })
          }
          dispatch({ type: 'event_received', turnId, event })
        },
      })
        .then(() => dispatch({ type: 'turn_ended', turnId }))
        .catch((error: unknown) => {
          if (requestController.signal.aborted) return
          if (error instanceof ApiError && error.status === 401) signOut()
          dispatch({ type: 'turn_failed', turnId, errorMessage: describeError(error) })
        })
        .finally(() => {
          // A dropped or aborted stream may still have changed the cart or placed an order.
          void queryClient.invalidateQueries({ queryKey: cartQueryKey })
          void queryClient.invalidateQueries({ queryKey: ['orders'] })
          if (activeRequestRef.current !== requestController) return
          activeRequestRef.current = null
          setIsReplying(false)
        })
    },
    [token, signOut, queryClient],
  )

  const startNewChat = useCallback(() => {
    activeRequestRef.current?.abort()
    activeRequestRef.current = null
    threadIdRef.current = createIdentifier()
    setIsReplying(false)
    dispatch({ type: 'conversation_cleared' })
  }, [])

  const chatSession = useMemo(
    () => ({ turns, isReplying, sendMessage, startNewChat }),
    [turns, isReplying, sendMessage, startNewChat],
  )

  return <ChatSessionContext.Provider value={chatSession}>{children}</ChatSessionContext.Provider>
}
