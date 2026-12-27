export const tokenStorageKey = 'eatzz.token'

export function readStoredToken(): string | null {
  return window.localStorage.getItem(tokenStorageKey)
}

export function storeToken(token: string): void {
  window.localStorage.setItem(tokenStorageKey, token)
}

export function clearStoredToken(): void {
  window.localStorage.removeItem(tokenStorageKey)
}
