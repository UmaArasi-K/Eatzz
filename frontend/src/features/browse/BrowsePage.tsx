import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { Button } from '../../components/ui/Button'
import { Card } from '../../components/ui/Card'
import { SelectField } from '../../components/ui/SelectField'
import { TextField } from '../../components/ui/TextField'
import { EmptyState, ErrorState, LoadingSkeleton } from '../../components/ui/states'
import type { RestaurantSearchResults } from '../../lib/apiTypes'
import { describeError } from '../../lib/formatting'
import { useAuthorizedRequest } from '../auth/useAuthorizedRequest'
import { RestaurantCard } from './RestaurantCard'
import { buildRestaurantSearchPath, emptyRestaurantFilters, type RestaurantFilters } from './restaurantFilters'

const cuisines = ['Biryani', 'Chinese', 'Desserts', 'Healthy', 'North Indian', 'Seafood', 'South Indian', 'Street Food']

function RestaurantFilterForm({ onSearch }: { onSearch: (filters: RestaurantFilters) => void }) {
  const [draft, setDraft] = useState(emptyRestaurantFilters)

  function submitFilters(event: FormEvent) {
    event.preventDefault()
    onSearch(draft)
  }

  return (
    <Card>
      <form role="search" onSubmit={submitFilters} className="grid items-end gap-3 sm:grid-cols-2 lg:grid-cols-[2fr_1fr_1fr_auto_auto]">
        <TextField label="Dish" type="search" placeholder="Dosa, biryani…" value={draft.dishQuery} onChange={(event) => setDraft({ ...draft, dishQuery: event.target.value })} />
        <SelectField label="Cuisine" value={draft.cuisine} onChange={(event) => setDraft({ ...draft, cuisine: event.target.value })}>
          <option value="">Any cuisine</option>
          {cuisines.map((cuisine) => (
            <option key={cuisine} value={cuisine}>
              {cuisine}
            </option>
          ))}
        </SelectField>
        <TextField label="Max price (₹)" type="number" min={1} value={draft.maximumPriceRupees} onChange={(event) => setDraft({ ...draft, maximumPriceRupees: event.target.value })} />
        <label className="flex min-h-11 items-center gap-2 text-sm font-semibold">
          <input type="checkbox" className="size-5 accent-amber-500" checked={draft.vegOnly} onChange={(event) => setDraft({ ...draft, vegOnly: event.target.checked })} />
          Veg only
        </label>
        <Button type="submit">Search</Button>
      </form>
    </Card>
  )
}

export function BrowsePage() {
  const request = useAuthorizedRequest()
  const [filters, setFilters] = useState(emptyRestaurantFilters)
  const searchPath = buildRestaurantSearchPath(filters)
  const restaurantsQuery = useQuery({
    queryKey: ['restaurants', searchPath],
    queryFn: () => request<RestaurantSearchResults>(searchPath),
    placeholderData: keepPreviousData,
  })
  const searchResults = restaurantsQuery.data

  return (
    <div className="flex flex-col gap-4">
      <h1 className="text-4xl font-extrabold">Browse restaurants</h1>
      <RestaurantFilterForm onSearch={setFilters} />
      {restaurantsQuery.isPending && <LoadingSkeleton label="Loading restaurants" />}
      {restaurantsQuery.isError && (
        <ErrorState message={describeError(restaurantsQuery.error)} onRetry={() => void restaurantsQuery.refetch()} />
      )}
      {searchResults && searchResults.blocked_match_count > 0 && (
        <p role="status" className="text-sm text-muted">
          {searchResults.blocked_match_count} matching dishes are hidden because they are not safe for you.
        </p>
      )}
      {searchResults?.restaurants.length === 0 && (
        <EmptyState title="Nothing matches">
          <p>Try a different dish or remove a filter.</p>
        </EmptyState>
      )}
      <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {searchResults?.restaurants.map((restaurant) => (
          <li key={restaurant.restaurant_id} className="animate-rise">
            <RestaurantCard restaurant={restaurant} />
          </li>
        ))}
      </ul>
    </div>
  )
}
