import type { ReactNode } from 'react'
import { joinClassNames } from '../../lib/classNames'

interface AlertProps {
  tone?: 'danger' | 'warning' | 'success'
  children: ReactNode
}

const toneClasses = {
  danger: 'bg-danger-soft text-danger',
  warning: 'bg-warning-soft text-warning',
  success: 'bg-success-soft text-success',
}

export function Alert({ tone = 'danger', children }: AlertProps) {
  return (
    <div role={tone === 'danger' ? 'alert' : 'status'} className={joinClassNames('rounded-2xl px-4 py-3 text-sm font-medium', toneClasses[tone])}>
      {children}
    </div>
  )
}
