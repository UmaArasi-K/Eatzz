export function formatRupees(amount: number): string {
  return `₹${amount.toLocaleString('en-IN')}`
}

export function formatLabel(identifier: string): string {
  const spaced = identifier.replaceAll('_', ' ').toLowerCase()
  return spaced.charAt(0).toUpperCase() + spaced.slice(1)
}

export function formatDateTime(isoTimestamp: string): string {
  const moment = new Date(isoTimestamp)
  if (Number.isNaN(moment.getTime())) return isoTimestamp
  return moment.toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' })
}

export function describeError(error: unknown): string {
  if (error instanceof Error && error.name !== 'TypeError') return error.message
  return 'Cannot reach Eatzz right now. Check your connection and try again.'
}
