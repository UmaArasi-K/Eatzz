import { useId, type InputHTMLAttributes } from 'react'
import { fieldControlClassNames } from './fieldStyles'

interface TextFieldProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string
  hint?: string
}

export function TextField({ label, hint, ...inputProps }: TextFieldProps) {
  const inputId = useId()
  const hintId = `${inputId}-hint`
  return (
    <div className="flex flex-col gap-1.5">
      <label htmlFor={inputId} className="text-sm font-semibold">
        {label}
      </label>
      <input id={inputId} aria-describedby={hint ? hintId : undefined} className={fieldControlClassNames} {...inputProps} />
      {hint && (
        <p id={hintId} className="text-xs text-muted">
          {hint}
        </p>
      )}
    </div>
  )
}
