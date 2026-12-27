export interface RestaurantFilters {
  dishQuery: string
  cuisine: string
  maximumPriceRupees: string
  vegOnly: boolean
}

export const emptyRestaurantFilters: RestaurantFilters = {
  dishQuery: '',
  cuisine: '',
  maximumPriceRupees: '',
  vegOnly: false,
}

const resultLimit = 20

export function buildRestaurantSearchPath(filters: RestaurantFilters): string {
  const searchParams = new URLSearchParams({ limit: String(resultLimit) })
  if (filters.dishQuery.trim()) searchParams.set('dish_query', filters.dishQuery.trim())
  if (filters.cuisine) searchParams.set('cuisine', filters.cuisine)
  if (filters.maximumPriceRupees) searchParams.set('max_price_rupees', filters.maximumPriceRupees)
  if (filters.vegOnly) searchParams.set('veg_only', 'true')
  return `/api/restaurants?${searchParams.toString()}`
}
