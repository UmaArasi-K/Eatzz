import { joinClassNames } from '../../lib/classNames'

export type ButtonVariant = 'primary' | 'secondary' | 'ghost' | 'danger'
export type ButtonSize = 'small' | 'medium' | 'large'

const variantClasses: Record<ButtonVariant, string> = {
  primary: 'bg-accent text-accent-ink shadow-soft hover:brightness-105',
  secondary: 'bg-raised text-ink border border-line hover:border-accent',
  ghost: 'text-ink hover:bg-sunken',
  danger: 'bg-danger-soft text-danger border border-danger/30 hover:border-danger',
}

const sizeClasses: Record<ButtonSize, string> = {
  small: 'min-h-9 px-3 text-sm',
  medium: 'min-h-11 px-5 text-sm',
  large: 'min-h-13 px-7 text-base',
}

export function buttonClassNames(variant: ButtonVariant = 'primary', size: ButtonSize = 'medium'): string {
  return joinClassNames(
    'inline-flex items-center justify-center gap-2 rounded-full font-semibold transition active:scale-[0.97]',
    'disabled:cursor-not-allowed disabled:opacity-50 disabled:active:scale-100',
    variantClasses[variant],
    sizeClasses[size],
  )
}
