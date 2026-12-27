import { ApiError, buildRequestHeaders, readApiError } from '../../lib/apiClient'
import { parseChatEvent, type ChatEvent } from './chatEvents'
import { createServerSentEventParser } from './sseParser'

export interface ChatStreamRequest {
  token: string
  threadId: string
  message: string
  signal: AbortSignal
  onEvent: (event: ChatEvent) => void
}

export async function streamChat({ token, threadId, message, signal, onEvent }: ChatStreamRequest): Promise<void> {
  const response = await fetch('/api/chat', {
    method: 'POST',
    headers: buildRequestHeaders(token, true),
    body: JSON.stringify({ thread_id: threadId, message }),
    signal,
  })
  if (!response.ok) throw await readApiError(response)
  if (!response.body) throw new ApiError('NO_STREAM', 'Genie did not send a reply.', response.status)

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  const parseChunk = createServerSentEventParser()
  let hasFinished = false

  for (;;) {
    const { done, value } = await reader.read()
    if (done) break
    for (const frame of parseChunk(decoder.decode(value, { stream: true }))) {
      const chatEvent = parseChatEvent(frame)
      if (!chatEvent) continue
      if (chatEvent.type === 'done') hasFinished = true
      onEvent(chatEvent)
    }
  }

  if (!hasFinished) throw new ApiError('STREAM_ENDED', 'The connection to Genie dropped. Please try again.', 0)
}
