import type { HTMLAttributes } from 'react'
import { joinClassNames } from '../../lib/classNames'

export function Card({ className, ...divProps }: HTMLAttributes<HTMLDivElement>) {
  return (
    <div className={joinClassNames('rounded-3xl border border-line bg-raised p-5 shadow-soft', className)} {...divProps} />
  )
}
