import { useMutation } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { Link, Navigate } from 'react-router'
import { Alert } from '../../components/ui/Alert'
import { Button } from '../../components/ui/Button'
import { TextField } from '../../components/ui/TextField'
import { apiRequest } from '../../lib/apiClient'
import type { AuthSession, ProfileDetails, Registration } from '../../lib/apiTypes'
import { describeError } from '../../lib/formatting'
import { ProfileFields } from '../profile/ProfileFields'
import { useAuth } from './authContext'
import { AuthLayout } from './AuthLayout'

const emptyProfile: ProfileDetails = {
  name: '',
  city: '',
  address: '',
  diet: 'nonveg',
  allergens: [],
  default_budget_rupees: 500,
}

function register(registration: Registration) {
  return apiRequest<AuthSession>('/api/auth/register', { method: 'POST', body: registration })
}

export function SignUpPage() {
  const { token, signIn } = useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [profile, setProfile] = useState(emptyProfile)
  const registerMutation = useMutation({ mutationFn: register, onSuccess: signIn })

  if (token) return <Navigate to="/" replace />

  function submitRegistration(event: FormEvent) {
    event.preventDefault()
    registerMutation.mutate({ email, password, ...profile })
  }

  return (
    <AuthLayout
      title="Create your account"
      subtitle="Tell us once, and Genie remembers what is safe for you."
      footer={
        <>
          Already have an account?{' '}
          <Link to="/login" className="font-semibold text-accent-strong underline">
            Log in
          </Link>
        </>
      }
    >
      <form onSubmit={submitRegistration} className="flex flex-col gap-4">
        <TextField label="Email" type="email" autoComplete="email" required value={email} onChange={(event) => setEmail(event.target.value)} />
        <TextField
          label="Password"
          type="password"
          autoComplete="new-password"
          required
          minLength={8}
          hint="At least 8 characters."
          value={password}
          onChange={(event) => setPassword(event.target.value)}
        />
        <ProfileFields profile={profile} onChange={setProfile} />
        {registerMutation.isError && <Alert>{describeError(registerMutation.error)}</Alert>}
        <Button type="submit" size="large" disabled={registerMutation.isPending}>
          {registerMutation.isPending ? 'Creating account…' : 'Sign up'}
        </Button>
      </form>
    </AuthLayout>
  )
}
