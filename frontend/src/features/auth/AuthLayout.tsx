import type { ReactNode } from 'react'
import { BrandMark } from '../../components/layout/BrandMark'
import { ThemeToggle } from '../../components/layout/ThemeToggle'
import { Card } from '../../components/ui/Card'

interface AuthLayoutProps {
  title: string
  subtitle: string
  children: ReactNode
  footer: ReactNode
}

export function AuthLayout({ title, subtitle, children, footer }: AuthLayoutProps) {
  return (
    <div className="mx-auto grid min-h-dvh max-w-5xl content-start gap-8 px-4 py-6 lg:grid-cols-2 lg:content-center lg:gap-14">
      <div className="flex flex-col gap-5 lg:sticky lg:top-10 lg:self-start">
        <div className="flex items-center justify-between">
          <BrandMark />
          <ThemeToggle />
        </div>
        <p className="font-display text-4xl font-extrabold leading-[1.05] tracking-tight sm:text-6xl">
          Crave it. <span className="text-accent-strong">Say it.</span> Eat it.
        </p>
        <p className="max-w-md text-lg text-muted">
          Genie finds dishes that fit your diet, skips your allergens and respects your budget.
        </p>
      </div>
      <main>
        <Card className="animate-rise sm:p-8">
          <h1 className="text-3xl font-extrabold">{title}</h1>
          <p className="mb-6 mt-1 text-muted">{subtitle}</p>
          {children}
          <p className="mt-5 text-center text-sm text-muted">{footer}</p>
        </Card>
      </main>
    </div>
  )
}
