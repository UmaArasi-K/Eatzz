import { BrowserRouter, Navigate, Outlet, Route, Routes } from 'react-router'
import { AppShell } from './components/layout/AppShell'
import { useAuth } from './features/auth/authContext'
import { LoginPage } from './features/auth/LoginPage'
import { RequireAuth } from './features/auth/RequireAuth'
import { SignUpPage } from './features/auth/SignUpPage'
import { BrowsePage } from './features/browse/BrowsePage'
import { MenuPage } from './features/browse/MenuPage'
import { ChatPage } from './features/chat/ChatPage'
import { ChatSessionProvider } from './features/chat/ChatSessionProvider'
import { OrdersPage } from './features/orders/OrdersPage'
import { ProfilePage } from './features/profile/ProfilePage'

function ChatSessionLayout() {
  const { token } = useAuth()
  // Keyed by token so a different account never sees the previous conversation or drafts.
  return (
    <ChatSessionProvider key={token}>
      <Outlet />
    </ChatSessionProvider>
  )
}

export function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/signup" element={<SignUpPage />} />
        <Route element={<RequireAuth />}>
          <Route element={<ChatSessionLayout />}>
            <Route element={<AppShell />}>
              <Route index element={<ChatPage />} />
              <Route path="browse" element={<BrowsePage />} />
              <Route path="restaurants/:restaurantId" element={<MenuPage />} />
              <Route path="orders" element={<OrdersPage />} />
              <Route path="profile" element={<ProfilePage />} />
            </Route>
          </Route>
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  )
}
