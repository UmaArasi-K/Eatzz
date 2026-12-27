import { useState } from 'react'
import { Button } from '../ui/Button'
import { applyTheme, readPreferredTheme, saveTheme, type Theme } from './themePreference'

export function ThemeToggle() {
  const [theme, setTheme] = useState<Theme>(readPreferredTheme)
  const nextTheme: Theme = theme === 'dark' ? 'light' : 'dark'

  function switchTheme() {
    applyTheme(nextTheme)
    saveTheme(nextTheme)
    setTheme(nextTheme)
  }

  return (
    <Button variant="ghost" size="small" onClick={switchTheme} aria-label={`Switch to ${nextTheme} theme`}>
      <span aria-hidden="true">{theme === 'dark' ? '☀' : '☾'}</span>
    </Button>
  )
}
