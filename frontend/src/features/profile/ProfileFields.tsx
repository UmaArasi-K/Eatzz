import { Alert } from '../../components/ui/Alert'
import { SelectField } from '../../components/ui/SelectField'
import { TextField } from '../../components/ui/TextField'
import type { Diet, ProfileDetails } from '../../lib/apiTypes'
import { describeError } from '../../lib/formatting'
import { AllergenPicker } from './AllergenPicker'
import { useCitiesQuery } from './profileQueries'

interface ProfileFieldsProps {
  profile: ProfileDetails
  onChange: (profile: ProfileDetails) => void
}

const dietOptions: Array<{ value: Diet; label: string }> = [
  { value: 'nonveg', label: 'Non-vegetarian (anything)' },
  { value: 'eggetarian', label: 'Eggetarian' },
  { value: 'veg', label: 'Vegetarian' },
  { value: 'jain', label: 'Jain' },
]

export function ProfileFields({ profile, onChange }: ProfileFieldsProps) {
  const citiesQuery = useCitiesQuery()

  function changeField<Field extends keyof ProfileDetails>(field: Field, value: ProfileDetails[Field]) {
    onChange({ ...profile, [field]: value })
  }

  return (
    <>
      <TextField label="Name" autoComplete="name" required value={profile.name} onChange={(event) => changeField('name', event.target.value)} />
      <SelectField label="City" required value={profile.city} onChange={(event) => changeField('city', event.target.value)}>
        <option value="">{citiesQuery.isPending ? 'Loading cities…' : 'Choose your city'}</option>
        {citiesQuery.data?.map((city) => (
          <option key={city} value={city}>
            {city}
          </option>
        ))}
      </SelectField>
      {citiesQuery.isError && <Alert>{describeError(citiesQuery.error)}</Alert>}
      <TextField
        label="Delivery address"
        autoComplete="street-address"
        required
        value={profile.address}
        onChange={(event) => changeField('address', event.target.value)}
      />
      <SelectField label="Diet" value={profile.diet} onChange={(event) => changeField('diet', event.target.value as Diet)}>
        {dietOptions.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </SelectField>
      <AllergenPicker selectedAllergens={profile.allergens} onChange={(allergens) => changeField('allergens', allergens)} />
      <TextField
        label="Default budget (₹)"
        type="number"
        inputMode="numeric"
        min={1}
        required
        value={profile.default_budget_rupees || ''}
        onChange={(event) => changeField('default_budget_rupees', Number(event.target.value))}
      />
    </>
  )
}
