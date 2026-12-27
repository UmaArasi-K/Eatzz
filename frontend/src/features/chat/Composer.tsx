import { useState, type FormEvent } from 'react'
import { Button } from '../../components/ui/Button'
import { fieldControlClassNames } from '../../components/ui/fieldStyles'

interface ComposerProps {
  isReplying: boolean
  suggestions: string[]
  onSend: (message: string) => void
}

export function Composer({ isReplying, suggestions, onSend }: ComposerProps) {
  const [draft, setDraft] = useState('')

  function submitDraft(event: FormEvent) {
    event.preventDefault()
    if (isReplying || !draft.trim()) return
    onSend(draft)
    setDraft('')
  }

  return (
    <div className="flex flex-col gap-2">
      <ul aria-label="Suggestions" className="flex gap-2 overflow-x-auto pb-1">
        {suggestions.map((suggestion) => (
          <li key={suggestion} className="shrink-0">
            <button
              type="button"
              disabled={isReplying}
              onClick={() => onSend(suggestion)}
              className="min-h-9 rounded-full border border-line bg-raised px-4 text-sm font-medium transition hover:border-accent active:scale-95 disabled:opacity-50"
            >
              {suggestion}
            </button>
          </li>
        ))}
      </ul>
      <form onSubmit={submitDraft} className="flex gap-2">
        <label htmlFor="chat-message" className="sr-only">
          Message Genie
        </label>
        <input
          id="chat-message"
          className={fieldControlClassNames}
          placeholder="What are you craving?"
          autoComplete="off"
          maxLength={2000}
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
        />
        <Button type="submit" disabled={isReplying || !draft.trim()}>
          Send
        </Button>
      </form>
    </div>
  )
}
