const discoverySuggestions = [
  'Suggest a dinner within my budget',
  'Something spicy, delivered fast',
  'Top rated South Indian near me',
]

const cartSuggestions = ['Place my order', "What's in my cart?", 'Add something sweet']

export function chooseSuggestions(cartItemCount: number): string[] {
  return cartItemCount > 0 ? cartSuggestions : discoverySuggestions
}
