export interface ServerSentFrame {
  event: string
  data: string
}

function parseFrame(block: string): ServerSentFrame | null {
  let event = 'message'
  const dataLines: string[] = []
  for (const line of block.split('\n')) {
    if (line === '' || line.startsWith(':')) continue
    const colonIndex = line.indexOf(':')
    const field = colonIndex === -1 ? line : line.slice(0, colonIndex)
    const value = colonIndex === -1 ? '' : line.slice(colonIndex + 1).replace(/^ /, '')
    if (field === 'event') event = value
    if (field === 'data') dataLines.push(value)
  }
  return dataLines.length === 0 ? null : { event, data: dataLines.join('\n') }
}

/** Keeps the unfinished tail between network chunks and returns every completed frame. */
export function createServerSentEventParser() {
  let pendingText = ''
  return function parseChunk(chunk: string): ServerSentFrame[] {
    pendingText = (pendingText + chunk).replaceAll('\r\n', '\n')
    const blocks = pendingText.split('\n\n')
    pendingText = blocks.pop() ?? ''
    return blocks.map(parseFrame).filter((frame) => frame !== null)
  }
}
