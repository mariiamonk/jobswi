import { useState, useEffect, useRef } from 'react'
import { Link, NavLink, Outlet, useLocation, useNavigate, Navigate } from 'react-router-dom'
import { Heart, Layers, UserRound, Shield, ChevronDown, LogOut, ArrowUpRight } from 'lucide-react'
import { request, saveToken } from '../api/client'
import type { User } from '../api/types'
import { useData } from '../shared/useData'
import { adminRole } from '../shared/format'
import { useNotice, type WorkspaceContext } from '../shared/hooks'
import { Avatar, Brand, Loading, Problem } from './UI'

export default function Workspace() {
  const { pathname, search } = useLocation()
  const preview =
    ['/search', '/favorites'].includes(pathname) &&
    new URLSearchParams(search).get('preview') === '1'
  return <Shell key={String(preview)} preview={preview} />
}

function Shell({ preview }: { preview: boolean }) {
  const { data, error, loading, reload } = useData<User>(preview ? null : '/auth/me')
  const [name, rename] = useState<string | null>()
  const user = data ? { ...data, name: name ?? data.name } : null
  const notice = useNotice()
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const menu = useRef<HTMLDetailsElement>(null)
  const [busy, setBusy] = useState(false)
  useEffect(() => {
    const expired = () => navigate('/login', { replace: true })
    const close = (e: Event) => {
      if (menu.current && !menu.current.contains(e.target as Node)) menu.current.open = false
    }
    const key = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && menu.current?.open) {
        menu.current.open = false
        menu.current.querySelector('summary')?.focus()
      }
    }
    window.addEventListener('session-expired', expired)
    document.addEventListener('pointerdown', close)
    document.addEventListener('focusin', close)
    document.addEventListener('keydown', key)
    return () => {
      window.removeEventListener('session-expired', expired)
      document.removeEventListener('pointerdown', close)
      document.removeEventListener('focusin', close)
      document.removeEventListener('keydown', key)
    }
  }, [navigate])
  async function logout() {
    if (busy) return
    setBusy(true)
    try {
      await request('/auth/logout', { method: 'POST', public: true })
      saveToken(null)
      navigate('/login', { replace: true })
    } catch {
      notice('Не удалось выйти. Проверь соединение и попробуй снова.', true)
    } finally {
      setBusy(false)
    }
  }
  if (loading) return <Loading>Загружаем аккаунт…</Loading>
  if (error)
    return (
      <main className="wrap content stack">
        <Problem text={error} retry={reload} />
        <div className="between">
          <Brand />
          <button className="btn outline" disabled={busy} onClick={logout}>
            <LogOut />
            Выйти
          </button>
        </div>
      </main>
    )
  const admin = adminRole(user?.role)
  if (pathname === '/admin' && !admin) return <Navigate replace to="/profile" />
  const suffix = preview ? '?preview=1' : ''
  return (
    <div className={'workspace' + (preview ? ' demo' : '')}>
      <a className="skip" href="#content">
        К содержимому
      </a>
      <header className="bar">
        <div className="wrap bar-inner">
          <Brand />
          <nav className="app-nav" aria-label="Главное меню">
            <NavLink to={'/search' + suffix}>
              <Layers />
              Вакансии
            </NavLink>
            <NavLink to={'/favorites' + suffix}>
              <Heart />
              Избранное
            </NavLink>
            {!preview && (
              <NavLink to="/profile">
                <UserRound />
                Профиль
              </NavLink>
            )}
            {admin && (
              <NavLink to="/admin">
                <Shield />
                Управление
              </NavLink>
            )}
          </nav>
          {user ? (
            <details className="account-menu" ref={menu} key={pathname}>
              <summary aria-label="Меню аккаунта">
                <Avatar name={user.name || user.email} />
                <span className="user-name">{user.name || user.email}</span>
                <ChevronDown />
              </summary>
              <div className="menu-list">
                <small>{user.email}</small>
                <Link
                  onClick={() => {
                    if (menu.current) menu.current.open = false
                  }}
                  to="/profile"
                >
                  <UserRound />
                  Мой профиль
                </Link>
                <button type="button" disabled={busy} onClick={logout}>
                  <LogOut />
                  Выйти
                </button>
              </div>
            </details>
          ) : (
            <Link to="/register" className="btn dark compact">
              Регистрация <ArrowUpRight />
            </Link>
          )}
        </div>
      </header>
      <main id="content" className="wrap content">
        {preview && (
          <aside className="demo-banner">
            <b>Демо</b>Данные только в этой вкладке.
          </aside>
        )}
        <Outlet context={{ user, preview, rename, logout } satisfies WorkspaceContext} />
      </main>
    </div>
  )
}
