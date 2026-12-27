import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { act, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router'
import { describe, expect, it, vi } from 'vitest'
import { AuthProvider } from './AuthProvider'
import { clearStoredToken, readStoredToken, storeToken, tokenStorageKey } from './authStorage'
import { LoginPage } from './LoginPage'
import { RequireAuth } from './RequireAuth'

function renderAt(path: string) {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <AuthProvider>
        <MemoryRouter initialEntries={[path]}>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route element={<RequireAuth />}>
              <Route path="/orders" element={<p>Private orders</p>} />
            </Route>
          </Routes>
        </MemoryRouter>
      </AuthProvider>
    </QueryClientProvider>,
  )
}

async function submitLogin() {
  const user = userEvent.setup()
  await user.type(screen.getByLabelText('Email'), 'asha@example.com')
  await user.type(screen.getByLabelText('Password'), 'test-password')
  await user.click(screen.getByRole('button', { name: 'Log in' }))
}

describe('authentication', () => {
  it('redirects to log in, then returns to the requested page and stores the token', async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({ token: 'test-token', profile: {} })))
    vi.stubGlobal('fetch', fetchMock)
    renderAt('/orders')

    await submitLogin()

    expect(await screen.findByText('Private orders')).toBeInTheDocument()
    expect(readStoredToken()).toBe('test-token')
    expect(fetchMock).toHaveBeenCalledWith('/api/auth/login', expect.objectContaining({ method: 'POST' }))
  })

  it('shows the server message when the credentials are wrong', async () => {
    const errorBody = { error: { code: 'INVALID_CREDENTIALS', message: 'Email or password is wrong.' } }
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify(errorBody), { status: 401 })))
    renderAt('/login')

    await submitLogin()

    expect(await screen.findByRole('alert')).toHaveTextContent('Email or password is wrong.')
    expect(readStoredToken()).toBeNull()
  })

  it('follows a log out in another tab', () => {
    storeToken('test-token')
    renderAt('/orders')
    expect(screen.getByText('Private orders')).toBeInTheDocument()

    clearStoredToken()
    act(() => void window.dispatchEvent(new StorageEvent('storage', { key: tokenStorageKey })))

    expect(screen.getByRole('button', { name: 'Log in' })).toBeInTheDocument()
  })
})
