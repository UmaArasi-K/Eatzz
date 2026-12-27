import { createContext, useContext } from 'react'
import type { ChatTurn } from './conversation'

export interface ChatSession {
  turns: ChatTurn[]
  isReplying: boolean
  sendMessage: (message: string) => void
  startNewChat: () => void
}

export const ChatSessionContext = createContext<ChatSession | null>(null)

export function useChatSession(): ChatSession {
  const chatSession = useContext(ChatSessionContext)
  if (!chatSession) throw new Error('useChatSession must be used inside ChatSessionProvider')
  return chatSession
}
