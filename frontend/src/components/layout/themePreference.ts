export type Theme = 'light' | 'dark'

const themeStorageKey = 'eatzz.theme'

export function readPreferredTheme(): Theme {
  const storedTheme = window.localStorage.getItem(themeStorageKey)
  if (storedTheme === 'light' || storedTheme === 'dark') return storedTheme
  return window.matchMedia?.('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
}

export function applyTheme(theme: Theme): void {
  document.documentElement.classList.toggle('dark', theme === 'dark')
}

export function saveTheme(theme: Theme): void {
  window.localStorage.setItem(themeStorageKey, theme)
}
