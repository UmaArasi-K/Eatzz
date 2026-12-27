import type { OrderView, PreviewView } from '../../lib/apiTypes'
import type { ChatEvent, ToolCall, ToolOutcome, TurnUsage } from './chatEvents'

export interface TracedToolCall extends ToolCall {
  outcome?: ToolOutcome
}

export interface ChatTurn {
  turnId: string
  userMessage: string
  replyText: string
  toolCalls: TracedToolCall[]
  confirmation?: PreviewView
  placedOrder?: OrderView
  errorMessage?: string
  usage?: TurnUsage
  isStreaming: boolean
}

export type ConversationAction =
  | { type: 'turn_started'; turnId: string; userMessage: string }
  | { type: 'event_received'; turnId: string; event: ChatEvent }
  | { type: 'turn_failed'; turnId: string; errorMessage: string }
  | { type: 'turn_ended'; turnId: string }
  | { type: 'conversation_cleared' }

/** True when the previous turn already asked about this same preview (large orders are confirmed twice). */
export function isRepeatedConfirmation(turns: ChatTurn[], turnIndex: number): boolean {
  const confirmationId = turns[turnIndex]?.confirmation?.confirmation_id
  return confirmationId !== undefined && turns[turnIndex - 1]?.confirmation?.confirmation_id === confirmationId
}

function applyChatEvent(turn: ChatTurn, event: ChatEvent): ChatTurn {
  switch (event.type) {
    case 'token':
      return { ...turn, replyText: turn.replyText + event.data.text }
    case 'tool_call':
      return { ...turn, toolCalls: [...turn.toolCalls, event.data] }
    case 'tool_result':
      return {
        ...turn,
        toolCalls: turn.toolCalls.map((toolCall) =>
          toolCall.call_id === event.data.call_id ? { ...toolCall, outcome: event.data } : toolCall,
        ),
      }
    case 'awaiting_confirmation':
      return { ...turn, confirmation: event.data }
    case 'order_placed':
      return { ...turn, placedOrder: event.data }
    case 'error':
      return { ...turn, errorMessage: event.data.message }
    case 'done':
      return { ...turn, usage: event.data, isStreaming: false }
    case 'cart':
      return turn
  }
}

function updateTurn(turns: ChatTurn[], turnId: string, change: (turn: ChatTurn) => ChatTurn): ChatTurn[] {
  return turns.map((turn) => (turn.turnId === turnId ? change(turn) : turn))
}

export function conversationReducer(turns: ChatTurn[], action: ConversationAction): ChatTurn[] {
  switch (action.type) {
    case 'turn_started':
      return [
        ...turns,
        { turnId: action.turnId, userMessage: action.userMessage, replyText: '', toolCalls: [], isStreaming: true },
      ]
    case 'event_received':
      return updateTurn(turns, action.turnId, (turn) => applyChatEvent(turn, action.event))
    case 'turn_failed':
      return updateTurn(turns, action.turnId, (turn) => ({ ...turn, errorMessage: action.errorMessage, isStreaming: false }))
    case 'turn_ended':
      return updateTurn(turns, action.turnId, (turn) => ({ ...turn, isStreaming: false }))
    case 'conversation_cleared':
      return []
  }
}
