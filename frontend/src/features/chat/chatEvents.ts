import type { CartView, OrderView, PreviewView } from '../../lib/apiTypes'
import type { ServerSentFrame } from './sseParser'

export interface ToolCall {
  call_id: string
  name: string
  arguments: unknown
}

export interface ToolOutcome {
  call_id: string
  name: string
  is_error: boolean
  summary: string
}

export interface TurnUsage {
  input_tokens: number
  output_tokens: number
  latency_ms: number
  tool_call_count: number
}

export type ChatEvent =
  | { type: 'token'; data: { text: string } }
  | { type: 'tool_call'; data: ToolCall }
  | { type: 'tool_result'; data: ToolOutcome }
  | { type: 'cart'; data: CartView }
  | { type: 'awaiting_confirmation'; data: PreviewView }
  | { type: 'order_placed'; data: OrderView }
  | { type: 'error'; data: { message: string } }
  | { type: 'done'; data: TurnUsage }

const chatEventTypes = new Set<string>([
  'token',
  'tool_call',
  'tool_result',
  'cart',
  'awaiting_confirmation',
  'order_placed',
  'error',
  'done',
])

export function parseChatEvent(frame: ServerSentFrame): ChatEvent | null {
  if (!chatEventTypes.has(frame.event)) return null
  try {
    const data: unknown = JSON.parse(frame.data)
    if (typeof data !== 'object' || data === null) return null
    return { type: frame.event, data } as ChatEvent
  } catch {
    return null
  }
}
