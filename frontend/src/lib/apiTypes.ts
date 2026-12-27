export type Diet = 'veg' | 'jain' | 'eggetarian' | 'nonveg'

export const ALLERGENS = ['dairy', 'egg', 'gluten', 'peanut', 'shellfish', 'soy', 'tree_nut'] as const
export type Allergen = (typeof ALLERGENS)[number]

export interface ProfileDetails {
  name: string
  city: string
  address: string
  diet: Diet
  allergens: string[]
  default_budget_rupees: number
}

export interface UserProfile extends ProfileDetails {
  user_id: string | number
}

export interface Credentials {
  email: string
  password: string
}

export type Registration = Credentials & ProfileDetails

export interface AuthSession {
  token: string
  profile: UserProfile
}

export interface DishView {
  dish_id: string
  name: string
  restaurant_id: string
  veg_type: string
  jain_friendly: boolean
  spice_level: number
  allergens: string[]
  price_rupees: number
  prep_minutes: number
  rating: number
  blocked_reason: string | null
}

export interface RestaurantView {
  restaurant_id: string
  name: string
  city: string
  cuisine: string
  rating: number
  is_open: boolean
  price_band: number | string
  delivery_eta_minutes: number | null
  matching_dishes: DishView[]
}

export interface RestaurantSearchResults {
  restaurants: RestaurantView[]
  blocked_match_count: number
  blocked_reasons: string[]
}

export interface RestaurantMenu {
  restaurant: RestaurantView
  dishes: DishView[]
}

export interface CartItem {
  dish_id: string
  name: string
  quantity: number
  unit_price_rupees: number
  line_total_rupees: number
}

export interface CartView {
  restaurant_id: string | null
  restaurant_name: string | null
  items: CartItem[]
  total_rupees: number
  delivery_eta_minutes: number | null
  budget_rupees: number
  exceeds_budget: boolean
  requires_high_value_confirmation: boolean
}

export interface PreviewView {
  confirmation_id: string
  expires_at: string
  cart: CartView
  requires_high_value_confirmation: boolean
}

export type OrderStatus = 'PLACED' | 'ACCEPTED' | 'PREPARING' | 'OUT_FOR_DELIVERY' | 'DELIVERED' | 'CANCELLED'

export interface OrderView {
  order_id: string
  status: OrderStatus
  restaurant_name: string
  items: CartItem[]
  total_rupees: number
  delivery_eta_minutes: number
  placed_at: string
}
