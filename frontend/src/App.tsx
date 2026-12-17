import { useEffect, lazy, Suspense } from 'react'
import { BrowserRouter, Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { Loading, Notices } from './components/UI'
import Workspace from './components/Workspace'
import HomePage from './pages/HomePage'
import AuthPage from './pages/AuthPage'
import SearchPage from './pages/SearchPage'
import ProfilePage from './pages/ProfilePage'
import FavoritesPage from './pages/FavoritesPage'

const AdminPage = lazy(() => import('./pages/AdminPage'))
const titles: Record<string, string> = {
  '/': 'Поиск работы',
  '/login': 'Вход',
  '/register': 'Регистрация',
  '/password-reset': 'Восстановление пароля',
  '/reset-password': 'Новый пароль',
  '/profile': 'Мой профиль',
  '/search': 'Вакансии',
  '/favorites': 'Избранное',
  '/admin': 'Управление',
}

function Router() {
  const { pathname, hash } = useLocation()
  useEffect(() => {
    document.title = 'JobSwi — ' + (titles[pathname] ?? titles['/'])
    if (hash) document.getElementById(hash.slice(1))?.scrollIntoView()
    else window.scrollTo({ top: 0, behavior: 'instant' })
  }, [pathname, hash])
  return (
    <Routes>
      <Route path="/" element={<HomePage />} />
      <Route path="/login" element={<AuthPage key="login" mode="login" />} />
      <Route path="/register" element={<AuthPage key="register" mode="register" />} />
      <Route path="/password-reset" element={<AuthPage key="request" mode="request" />} />
      <Route path="/reset-password" element={<AuthPage key="reset" mode="reset" />} />
      <Route element={<Workspace />}>
        <Route path="/search" element={<SearchPage />} />
        <Route path="/favorites" element={<FavoritesPage />} />
        <Route path="/profile" element={<ProfilePage />} />
        <Route
          path="/admin"
          element={
            <Suspense fallback={<Loading />}>
              <AdminPage />
            </Suspense>
          }
        />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <Notices>
        <Router />
      </Notices>
    </BrowserRouter>
  )
}
