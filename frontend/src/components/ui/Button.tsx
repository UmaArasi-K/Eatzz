import type { ComponentPropsWithRef } from 'react'
import { joinClassNames } from '../../lib/classNames'
import { buttonClassNames, type ButtonSize, type ButtonVariant } from './buttonStyles'

interface ButtonProps extends ComponentPropsWithRef<'button'> {
  variant?: ButtonVariant
  size?: ButtonSize
}

export function Button({ variant, size, className, type = 'button', ...buttonProps }: ButtonProps) {
  return <button type={type} className={joinClassNames(buttonClassNames(variant, size), className)} {...buttonProps} />
}
