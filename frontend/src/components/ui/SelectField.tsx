import { useId, type SelectHTMLAttributes } from 'react'
import { fieldControlClassNames } from './fieldStyles'

interface SelectFieldProps extends SelectHTMLAttributes<HTMLSelectElement> {
  label: string
}

export function SelectField({ label, children, ...selectProps }: SelectFieldProps) {
  const selectId = useId()
  return (
    <div className="flex flex-col gap-1.5">
      <label htmlFor={selectId} className="text-sm font-semibold">
        {label}
      </label>
      <select id={selectId} className={fieldControlClassNames} {...selectProps}>
        {children}
      </select>
    </div>
  )
}
