import { useEffect, useState } from 'react'

/** Becomes true once the given epoch time is reached. An unreadable time never passes. */
export function useHasTimePassed(epochMs: number): boolean {
  const [hasPassed, setHasPassed] = useState(() => Date.now() >= epochMs)

  useEffect(() => {
    if (hasPassed || Number.isNaN(epochMs)) return
    const timer = window.setTimeout(() => setHasPassed(true), Math.max(0, epochMs - Date.now()))
    return () => window.clearTimeout(timer)
  }, [epochMs, hasPassed])

  return hasPassed
}
