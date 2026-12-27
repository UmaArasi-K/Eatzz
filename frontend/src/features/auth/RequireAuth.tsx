import { Navigate, Outlet, useLocation } from 'react-router'
import { useAuth } from './authContext'

export function RequireAuth() {
  const { token } = useAuth()
  const location = useLocation()
  if (!token) return <Navigate to="/login" replace state={{ from: location.pathname }} />
  return <Outlet />
}
