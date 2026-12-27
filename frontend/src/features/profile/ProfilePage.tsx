import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { Alert } from '../../components/ui/Alert'
import { Button } from '../../components/ui/Button'
import { Card } from '../../components/ui/Card'
import { ErrorState, LoadingSkeleton } from '../../components/ui/states'
import type { ProfileDetails, UserProfile } from '../../lib/apiTypes'
import { describeError } from '../../lib/formatting'
import { useAuthorizedRequest } from '../auth/useAuthorizedRequest'
import { ProfileFields } from './ProfileFields'
import { profileQueryKey, useProfileQuery } from './profileQueries'

function pickEditableDetails(profile: UserProfile): ProfileDetails {
  const { name, city, address, diet, allergens, default_budget_rupees } = profile
  return { name, city, address: address ?? '', diet, allergens, default_budget_rupees }
}

function ProfileForm({ savedProfile }: { savedProfile: UserProfile }) {
  const request = useAuthorizedRequest()
  const queryClient = useQueryClient()
  const [draft, setDraft] = useState(() => pickEditableDetails(savedProfile))
  const saveMutation = useMutation({
    mutationFn: (details: ProfileDetails) => request<UserProfile>('/api/profile', { method: 'PUT', body: details }),
    onSuccess: (updatedProfile) => {
      queryClient.setQueryData(profileQueryKey, updatedProfile)
      // Diet and allergens change what is blocked everywhere else.
      for (const queryKey of [['cart'], ['menu'], ['restaurants']]) void queryClient.invalidateQueries({ queryKey })
    },
  })

  function changeDraft(details: ProfileDetails) {
    saveMutation.reset()
    setDraft(details)
  }

  function submitProfile(event: FormEvent) {
    event.preventDefault()
    saveMutation.mutate(draft)
  }

  return (
    <form onSubmit={submitProfile} className="flex flex-col gap-4">
      <ProfileFields profile={draft} onChange={changeDraft} />
      {saveMutation.isError && <Alert>{describeError(saveMutation.error)}</Alert>}
      {saveMutation.isSuccess && <Alert tone="success">Profile saved.</Alert>}
      <Button type="submit" size="large" disabled={saveMutation.isPending}>
        {saveMutation.isPending ? 'Saving…' : 'Save changes'}
      </Button>
    </form>
  )
}

export function ProfilePage() {
  const profileQuery = useProfileQuery()
  return (
    <div className="mx-auto flex w-full max-w-xl flex-col gap-5">
      <h1 className="text-4xl font-extrabold">Your profile</h1>
      {profileQuery.isPending && <LoadingSkeleton label="Loading your profile" />}
      {profileQuery.isError && <ErrorState message={describeError(profileQuery.error)} onRetry={() => void profileQuery.refetch()} />}
      {profileQuery.data && (
        <Card className="animate-rise">
          <ProfileForm savedProfile={profileQuery.data} />
        </Card>
      )}
    </div>
  )
}
