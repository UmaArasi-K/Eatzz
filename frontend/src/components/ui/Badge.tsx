import type { ReactNode } from 'react'
import { joinClassNames } from '../../lib/classNames'

export type BadgeTone = 'neutral' | 'success' | 'warning' | 'danger'

const toneClasses: Record<BadgeTone, string> = {
  neutral: 'bg-sunken text-ink',
  success: 'bg-success-soft text-success',
  warning: 'bg-warning-soft text-warning',
  danger: 'bg-danger-soft text-danger',
}

export function Badge({ tone = 'neutral', children }: { tone?: BadgeTone; children: ReactNode }) {
  return (
    <span className={joinClassNames('inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold', toneClasses[tone])}>
      {children}
    </span>
  )
}
