import { Badge } from '../../components/ui/Badge'
import { formatLabel } from '../../lib/formatting'
import type { TracedToolCall } from './conversation'

function describeArguments(toolArguments: unknown): string {
  if (typeof toolArguments !== 'object' || toolArguments === null) return ''
  return Object.entries(toolArguments)
    .filter(([, value]) => value !== null && value !== undefined)
    .map(([name, value]) => `${formatLabel(name)}: ${typeof value === 'object' ? JSON.stringify(value) : String(value)}`)
    .join(' · ')
}

function ToolStatusBadge({ toolCall, isStreaming }: { toolCall: TracedToolCall; isStreaming: boolean }) {
  if (!toolCall.outcome) return <Badge tone="warning">{isStreaming ? 'Running' : 'Interrupted'}</Badge>
  return toolCall.outcome.is_error ? <Badge tone="danger">Refused</Badge> : <Badge tone="success">Done</Badge>
}

export function ToolTrace({ toolCalls, isStreaming }: { toolCalls: TracedToolCall[]; isStreaming: boolean }) {
  if (toolCalls.length === 0) return null
  const stepLabel = toolCalls.length === 1 ? '1 step' : `${toolCalls.length} steps`
  return (
    <details className="rounded-2xl border border-line bg-sunken/60 text-sm">
      <summary className="cursor-pointer px-4 py-2 font-semibold text-muted">What Genie did ({stepLabel})</summary>
      <ol className="flex flex-col gap-3 px-4 pb-3">
        {toolCalls.map((toolCall) => (
          <li key={toolCall.call_id} className="border-t border-line pt-3">
            <div className="flex items-center justify-between gap-2">
              <span className="font-semibold">{formatLabel(toolCall.name)}</span>
              <ToolStatusBadge toolCall={toolCall} isStreaming={isStreaming} />
            </div>
            <p className="break-words text-xs text-muted">{describeArguments(toolCall.arguments)}</p>
            {toolCall.outcome && <p className="mt-1 break-words">{toolCall.outcome.summary}</p>}
          </li>
        ))}
      </ol>
    </details>
  )
}
