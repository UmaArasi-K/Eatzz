import { expect, test, type Page, type Route } from '@playwright/test'

const profile = {
  user_id: 'U1',
  name: 'Asha Rao',
  city: 'Chennai',
  address: '12 Lake Road',
  diet: 'veg',
  allergens: ['peanut'],
  default_budget_rupees: 500,
}

const emptyCart = {
  restaurant_id: null,
  restaurant_name: null,
  items: [],
  total_rupees: 0,
  delivery_eta_minutes: null,
  budget_rupees: 500,
  exceeds_budget: false,
  requires_high_value_confirmation: false,
}

const filledCart = {
  ...emptyCart,
  restaurant_id: 'R001',
  restaurant_name: 'Chaat Hub',
  items: [{ dish_id: 'D1', name: 'Masala Dosa', quantity: 1, unit_price_rupees: 180, line_total_rupees: 180 }],
  total_rupees: 180,
  delivery_eta_minutes: 30,
}

const doneFrame = { input_tokens: 1, output_tokens: 1, latency_ms: 1, tool_call_count: 1 }

function toEventStream(events: Array<[string, unknown]>): string {
  return events.map(([name, data]) => `event: ${name}\ndata: ${JSON.stringify(data)}\n\n`).join('')
}

const orderRequestReply = toEventStream([
  ['tool_call', { call_id: '1', name: 'preview_order', arguments: {} }],
  ['tool_result', { call_id: '1', name: 'preview_order', is_error: false, summary: 'Preview ready' }],
  ['token', { text: 'Here is your order. ' }],
  ['token', { text: 'Shall I place it?' }],
  ['cart', filledCart],
  [
    'awaiting_confirmation',
    { confirmation_id: 'C1', expires_at: new Date(Date.now() + 600_000).toISOString(), cart: filledCart, requires_high_value_confirmation: false },
  ],
  ['done', doneFrame],
])

const confirmationReply = toEventStream([
  ['token', { text: 'Done, your food is on the way.' }],
  ['order_placed', { order_id: 'O1', status: 'PLACED', restaurant_name: 'Chaat Hub', items: filledCart.items, total_rupees: 180, delivery_eta_minutes: 30, placed_at: '2026-12-27T15:50:00Z' }],
  ['cart', emptyCart],
  ['done', doneFrame],
])

async function mockBackend(page: Page, sentMessages: string[]) {
  let currentCart: unknown = emptyCart
  await page.route('**/api/**', async (route: Route) => {
    const path = new URL(route.request().url()).pathname
    if (path === '/api/cities') return route.fulfill({ json: ['Chennai', 'Pune'] })
    if (path === '/api/auth/register') return route.fulfill({ json: { token: 'test-token', profile } })
    if (path === '/api/profile') return route.fulfill({ json: profile })
    if (path === '/api/cart') return route.fulfill({ json: currentCart })
    if (path === '/api/restaurants/R001/menu') return route.fulfill({ json: { restaurant: {}, dishes: [] } })
    if (path === '/api/chat') {
      const { message } = route.request().postDataJSON() as { message: string }
      sentMessages.push(message)
      const isConfirmation = message === 'yes'
      currentCart = isConfirmation ? emptyCart : filledCart
      return route.fulfill({ contentType: 'text/event-stream', body: isConfirmation ? confirmationReply : orderRequestReply })
    }
    return route.fulfill({ status: 404, json: { error: { code: 'NOT_FOUND', message: 'Not mocked' } } })
  })
}

test('a new user signs up, chats with Genie and confirms an order', async ({ page }) => {
  const sentMessages: string[] = []
  await mockBackend(page, sentMessages)

  await page.goto('/signup')
  await page.getByLabel('Email').fill('asha@example.com')
  await page.getByLabel('Password').fill('test-password')
  await page.getByLabel('Name').fill('Asha Rao')
  await page.getByLabel('City').selectOption('Chennai')
  await page.getByLabel('Delivery address').fill('12 Lake Road')
  await page.getByLabel('Diet').selectOption('veg')
  await page.getByRole('button', { name: 'Peanut' }).click()
  await page.getByRole('button', { name: 'Sign up' }).click()

  await page.getByLabel('Message Genie').fill('Order me a dosa')
  await page.getByRole('button', { name: 'Send' }).click()

  await expect(page.getByText('Here is your order. Shall I place it?')).toBeVisible()
  await expect(page.getByRole('complementary').getByText('Masala Dosa')).toBeVisible()
  await page.getByText('What Genie did (1 step)').click()
  await expect(page.getByText('Preview ready')).toBeVisible()

  await page.getByRole('button', { name: 'Yes, place it' }).click()

  await expect(page.getByText(/Order placed at Chaat Hub/)).toBeVisible()
  await expect(page.getByRole('complementary').getByText('Your cart is empty')).toBeVisible()
  expect(sentMessages).toEqual(['Order me a dosa', 'yes'])
})
