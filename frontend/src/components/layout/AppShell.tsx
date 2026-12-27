import { NavLink, Outlet } from 'react-router'
import { useAuth } from '../../features/auth/authContext'
import { joinClassNames } from '../../lib/classNames'
import { Button } from '../ui/Button'
import { BrandMark } from './BrandMark'
import { ThemeToggle } from './ThemeToggle'

const navigationLinks = [
  { to: '/', label: 'Genie' },
  { to: '/browse', label: 'Browse' },
  { to: '/orders', label: 'Orders' },
  { to: '/profile', label: 'Profile' },
]

function navigationLinkClassNames({ isActive }: { isActive: boolean }) {
  return joinClassNames(
    'flex-1 rounded-full px-4 py-2 text-center text-sm font-semibold transition sm:flex-none',
    isActive ? 'bg-accent text-accent-ink' : 'text-muted hover:bg-sunken hover:text-ink',
  )
}

export function AppShell() {
  const { signOut } = useAuth()
  return (
    <div className="mx-auto flex min-h-dvh max-w-6xl flex-col px-4 pb-24 sm:pb-8">
      <a href="#main-content" className="sr-only focus:not-sr-only focus:mt-2 focus:underline">
        Skip to content
      </a>
      <header className="flex items-center justify-between gap-3 py-4">
        <BrandMark />
        <nav
          aria-label="Main"
          className="fixed inset-x-3 bottom-3 z-30 flex gap-1 rounded-full border border-line bg-raised p-1.5 shadow-soft sm:static sm:shadow-none"
        >
          {navigationLinks.map((link) => (
            <NavLink key={link.to} to={link.to} end={link.to === '/'} className={navigationLinkClassNames}>
              {link.label}
            </NavLink>
          ))}
        </nav>
        <div className="flex items-center gap-1">
          <ThemeToggle />
          <Button variant="ghost" size="small" onClick={signOut}>
            Log out
          </Button>
        </div>
      </header>
      <main id="main-content" className="flex flex-1 flex-col">
        <Outlet />
      </main>
    </div>
  )
}
