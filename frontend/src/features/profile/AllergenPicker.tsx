import { ALLERGENS } from '../../lib/apiTypes'
import { joinClassNames } from '../../lib/classNames'
import { formatLabel } from '../../lib/formatting'

interface AllergenPickerProps {
  selectedAllergens: string[]
  onChange: (allergens: string[]) => void
}

function toggleAllergen(selectedAllergens: string[], allergen: string): string[] {
  return selectedAllergens.includes(allergen)
    ? selectedAllergens.filter((selected) => selected !== allergen)
    : [...selectedAllergens, allergen]
}

export function AllergenPicker({ selectedAllergens, onChange }: AllergenPickerProps) {
  return (
    <fieldset>
      <legend className="mb-2 text-sm font-semibold">Allergens to avoid</legend>
      <div className="flex flex-wrap gap-2">
        {ALLERGENS.map((allergen) => {
          const isSelected = selectedAllergens.includes(allergen)
          return (
            <button
              key={allergen}
              type="button"
              aria-pressed={isSelected}
              onClick={() => onChange(toggleAllergen(selectedAllergens, allergen))}
              className={joinClassNames(
                'min-h-10 rounded-full border px-4 text-sm font-semibold transition active:scale-95',
                isSelected ? 'border-danger bg-danger-soft text-danger' : 'border-line bg-raised hover:border-accent',
              )}
            >
              {isSelected && <span aria-hidden="true">✕ </span>}
              {formatLabel(allergen)}
            </button>
          )
        })}
      </div>
    </fieldset>
  )
}
