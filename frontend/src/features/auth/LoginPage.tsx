import { useMutation } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { Link, Navigate, useLocation } from 'react-router'
import { Alert } from '../../components/ui/Alert'
import { Button } from '../../components/ui/Button'
import { TextField } from '../../components/ui/TextField'
import { apiRequest } from '../../lib/apiClient'
import type { AuthSession, Credentials } from '../../lib/apiTypes'
import { describeError } from '../../lib/formatting'
import { useAuth } from './authContext'
import { AuthLayout } from './AuthLayout'

function logIn(credentials: Credentials) {
  return apiRequest<AuthSession>('/api/auth/login', { method: 'POST', body: credentials })
}

export function LoginPage() {
  const { token, signIn } = useAuth()
  const location = useLocation()
  const [credentials, setCredentials] = useState<Credentials>({ email: '', password: '' })
  const loginMutation = useMutation({ mutationFn: logIn, onSuccess: signIn })
  const returnPath = (location.state as { from?: string } | null)?.from ?? '/'

  if (token) return <Navigate to={returnPath} replace />

  function submitCredentials(event: FormEvent) {
    event.preventDefault()
    loginMutation.mutate(credentials)
  }

  return (
    <AuthLayout
      title="Welcome back"
      subtitle="Log in to chat with Genie."
      footer={
        <>
          New here?{' '}
          <Link to="/signup" className="font-semibold text-accent-strong underline">
            Create an account
          </Link>
        </>
      }
    >
      <form onSubmit={submitCredentials} className="flex flex-col gap-4">
        <TextField
          label="Email"
          type="email"
          autoComplete="email"
          required
          value={credentials.email}
          onChange={(event) => setCredentials({ ...credentials, email: event.target.value })}
        />
        <TextField
          label="Password"
          type="password"
          autoComplete="current-password"
          required
          value={credentials.password}
          onChange={(event) => setCredentials({ ...credentials, password: event.target.value })}
        />
        {loginMutation.isError && <Alert>{describeError(loginMutation.error)}</Alert>}
        <Button type="submit" size="large" disabled={loginMutation.isPending}>
          {loginMutation.isPending ? 'Logging in…' : 'Log in'}
        </Button>
      </form>
    </AuthLayout>
  )
}
