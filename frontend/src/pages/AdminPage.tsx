import { useEffect, useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'

import { apiFetch, getErrorMessage } from '../api/client'
import './AdminPage.css'

type AdminUser = {
  id: number
  email: string
  name: string | null
  role: string
  is_email_verified: boolean
  is_active: boolean
  created_at: string
}

type AdminStats = {
  total_users: number
  active_users: number
  blocked_users: number
  total_vacancies: number
  open_vacancies: number
  total_searches: number
}

type AdminUsersResponse = {
  items: AdminUser[]
  total: number
  page: number
  per_page: number
}

const CURRENT_YEAR = new Date().getFullYear()

const emptyStats: AdminStats = {
  total_users: 0,
  active_users: 0,
  blocked_users: 0,
  total_vacancies: 0,
  open_vacancies: 0,
  total_searches: 0,
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat('ru-RU', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  }).format(new Date(value))
}

function AdminPage() {
  const navigate = useNavigate()

  const [stats, setStats] = useState<AdminStats>(emptyStats)
  const [currentAdmin, setCurrentAdmin] = useState<{ id: number; role: string } | null>(null)
  const [usersPage, setUsersPage] = useState<AdminUsersResponse>({
    items: [],
    total: 0,
    page: 1,
    per_page: 20,
  })
  const [query, setQuery] = useState('')
  const [isLoading, setIsLoading] = useState(true)
  const [isUsersLoading, setIsUsersLoading] = useState(false)
  const [busyUserId, setBusyUserId] = useState<number | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false

    async function loadAdminPage() {
      setIsLoading(true)
      setError(null)

      try {
        const meResponse = await apiFetch('/api/v1/auth/me')

        if (meResponse.status === 401) {
          navigate('/login', { replace: true })
          return
        }

        if (!meResponse.ok) {
          throw new Error(
            await getErrorMessage(meResponse, 'Не удалось проверить права доступа.'),
          )
        }

        const currentUser = (await meResponse.json()) as { id: number; role: string }

        if (currentUser.role !== 'admin' && currentUser.role !== 'superadmin') {
          navigate('/profile', { replace: true })
          return
        }
        if (!cancelled) setCurrentAdmin(currentUser)

        const params = new URLSearchParams({ page: '1', per_page: '20' })
        const [statsResponse, usersResponse] = await Promise.all([
          apiFetch('/api/v1/admin/dashboard'),
          apiFetch(`/api/v1/admin/users?${params.toString()}`),
        ])

        if (statsResponse.status === 401 || usersResponse.status === 401) {
          navigate('/login', { replace: true })
          return
        }

        if (statsResponse.status === 403 || usersResponse.status === 403) {
          navigate('/profile', { replace: true })
          return
        }

        if (!statsResponse.ok) {
          throw new Error(
            await getErrorMessage(statsResponse, 'Не удалось загрузить статистику.'),
          )
        }

        if (!usersResponse.ok) {
          throw new Error(
            await getErrorMessage(usersResponse, 'Не удалось загрузить пользователей.'),
          )
        }

        const [statsData, usersData] = await Promise.all([
          statsResponse.json() as Promise<AdminStats>,
          usersResponse.json() as Promise<AdminUsersResponse>,
        ])

        if (cancelled) return
        setStats(statsData)
        setUsersPage(usersData)
      } catch (loadError) {
        if (!cancelled) {
          setError(
            loadError instanceof Error
              ? loadError.message
              : 'Не удалось загрузить административную панель.',
          )
        }
      } finally {
        if (!cancelled) setIsLoading(false)
      }
    }

    void loadAdminPage()

    return () => {
      cancelled = true
    }
  }, [navigate])

  async function loadUsers(search: string, page: number) {
    setIsUsersLoading(true)
    setError(null)

    try {
      const params = new URLSearchParams({
        page: String(page),
        per_page: String(usersPage.per_page),
      })
      if (search.trim()) params.set('q', search.trim())

      const response = await apiFetch(`/api/v1/admin/users?${params.toString()}`)

      if (response.status === 401) {
        navigate('/login', { replace: true })
        return
      }
      if (response.status === 403) {
        navigate('/profile', { replace: true })
        return
      }
      if (!response.ok) {
        throw new Error(
          await getErrorMessage(response, 'Не удалось загрузить пользователей.'),
        )
      }

      setUsersPage((await response.json()) as AdminUsersResponse)
    } catch (loadError) {
      setError(
        loadError instanceof Error
          ? loadError.message
          : 'Не удалось загрузить пользователей.',
      )
    } finally {
      setIsUsersLoading(false)
    }
  }

  async function handleSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    await loadUsers(query, 1)
  }

  async function handleUserStatus(user: AdminUser) {
    const nextIsActive = !user.is_active
    setBusyUserId(user.id)
    setError(null)
    setNotice(null)

    try {
      const response = await apiFetch(
        `/api/v1/admin/users/${user.id}/status`,
        {
          method: 'PATCH',
          body: JSON.stringify({ is_active: nextIsActive }),
        },
      )

      if (!response.ok) {
        throw new Error(
          await getErrorMessage(response, 'Не удалось изменить статус аккаунта.'),
        )
      }

      const updatedUser = (await response.json()) as AdminUser
      setUsersPage(current => ({
        ...current,
        items: current.items.map(item =>
          item.id === updatedUser.id ? updatedUser : item,
        ),
      }))
      setStats(current => ({
        ...current,
        active_users: current.active_users + (nextIsActive ? 1 : -1),
        blocked_users: current.blocked_users + (nextIsActive ? -1 : 1),
      }))
      setNotice(
        nextIsActive
          ? `Доступ для ${user.email} восстановлен.`
          : `Аккаунт ${user.email} заблокирован.`,
      )
    } catch (actionError) {
      setError(
        actionError instanceof Error
          ? actionError.message
          : 'Не удалось изменить статус аккаунта.',
      )
    } finally {
      setBusyUserId(null)
    }
  }

  async function handleUserRole(user: AdminUser) {
    const nextRole = user.role === 'admin' ? 'user' : 'admin'
    setBusyUserId(user.id)
    setError(null)
    setNotice(null)

    try {
      const response = await apiFetch(
        `/api/v1/admin/users/${user.id}/role`,
        {
          method: 'PATCH',
          body: JSON.stringify({ role: nextRole }),
        },
      )

      if (!response.ok) {
        throw new Error(
          await getErrorMessage(response, 'Не удалось изменить роль пользователя.'),
        )
      }

      const updatedUser = (await response.json()) as AdminUser
      setUsersPage(current => ({
        ...current,
        items: current.items.map(item =>
          item.id === updatedUser.id ? updatedUser : item,
        ),
      }))
      setNotice(
        nextRole === 'admin'
          ? `${user.email} теперь администратор.`
          : `Права администратора для ${user.email} сняты.`,
      )
    } catch (actionError) {
      setError(
        actionError instanceof Error
          ? actionError.message
          : 'Не удалось изменить роль пользователя.',
      )
    } finally {
      setBusyUserId(null)
    }
  }

  const totalPages = Math.max(1, Math.ceil(usersPage.total / usersPage.per_page))

  return (
    <div className="admin-page">
      <header className="admin-header">
        <Link className="brand" to="/" aria-label="Jobswi — главная">
          <span className="brand-word">
            job<span className="brand-accent">swi</span>
          </span>
        </Link>
        <nav aria-label="Навигация администратора">
          <Link to="/profile">Профиль</Link>
          <Link to="/search">Поиск</Link>
          <Link to="/favorites">Избранное</Link>
          <span className="admin-nav-current">Администрирование</span>
        </nav>
      </header>

      <main className="admin-main">
        <div className="admin-heading">
          <p className="admin-eyebrow"><span /> ПАНЕЛЬ УПРАВЛЕНИЯ</p>
          <h1>Администрирование <span>JobSwi</span></h1>
          <p>Пользователи и состояние базы вакансий.</p>
        </div>

        {error && <div className="admin-message admin-message-error" role="alert">{error}</div>}
        {notice && <div className="admin-message admin-message-success" role="status">{notice}</div>}

        {isLoading ? (
          <div className="admin-panel admin-loading">Загружаем данные…</div>
        ) : (
          <>
            <section className="admin-stats" aria-label="Статистика проекта">
              <article className="admin-stat admin-stat-highlight">
                <span>Пользователи</span>
                <strong>{stats.total_users}</strong>
                <small>{stats.active_users} активных</small>
              </article>
              <article className="admin-stat">
                <span>Заблокировано</span>
                <strong>{stats.blocked_users}</strong>
                <small>аккаунтов</small>
              </article>
              <article className="admin-stat">
                <span>Вакансии</span>
                <strong>{stats.total_vacancies}</strong>
                <small>{stats.open_vacancies} актуальных</small>
              </article>
              <article className="admin-stat">
                <span>Поисковые профили</span>
                <strong>{stats.total_searches}</strong>
                <small>создано пользователями</small>
              </article>
            </section>

            <section className="admin-panel">
              <div className="admin-panel-heading">
                <div>
                  <p className="admin-section-label">АККАУНТЫ</p>
                  <h2>Пользователи</h2>
                </div>
                <span className="admin-total">Всего: {usersPage.total}</span>
              </div>

              <form className="admin-search" onSubmit={handleSearch}>
                <input
                  aria-label="Поиск пользователя"
                  placeholder="Имя или электронная почта"
                  value={query}
                  onChange={event => setQuery(event.target.value)}
                />
                <button type="submit" disabled={isUsersLoading}>
                  {isUsersLoading ? 'Ищем…' : 'Найти'}
                </button>
              </form>

              {isUsersLoading ? (
                <p className="admin-empty">Обновляем список…</p>
              ) : usersPage.items.length === 0 ? (
                <p className="admin-empty">Пользователи не найдены.</p>
              ) : (
                <div className="admin-table-wrap">
                  <table className="admin-table">
                    <thead>
                      <tr>
                        <th>Пользователь</th>
                        <th>Роль</th>
                        <th>Регистрация</th>
                        <th>Статус</th>
                        <th>Действие</th>
                      </tr>
                    </thead>
                    <tbody>
                      {usersPage.items.map(user => (
                        <tr key={user.id}>
                          <td>
                            <strong>{user.name || 'Без имени'}</strong>
                            <span>{user.email}</span>
                            {!user.is_email_verified && <small className="admin-unverified">Почта не подтверждена</small>}
                          </td>
                          <td>
                            <span className={`admin-role ${user.role !== 'user' ? 'is-admin' : ''}`}>
                              {user.role === 'superadmin'
                                ? 'Главный администратор'
                                : user.role === 'admin'
                                  ? 'Администратор'
                                  : 'Пользователь'}
                            </span>
                          </td>
                          <td>{formatDate(user.created_at)}</td>
                          <td>
                            <span className={`admin-status ${user.is_active ? 'is-active' : 'is-blocked'}`}>
                              {user.is_active ? 'Активен' : 'Заблокирован'}
                            </span>
                          </td>
                          <td>
                            <div className="admin-row-actions">
                              <button
                                className={`admin-action ${user.is_active ? 'is-danger' : 'is-restore'}`}
                                type="button"
                                disabled={busyUserId === user.id || user.role !== 'user'}
                                title={user.role !== 'user' ? 'Аккаунты администраторов нельзя блокировать' : undefined}
                                onClick={() => void handleUserStatus(user)}
                              >
                                {busyUserId === user.id
                                  ? 'Сохраняем…'
                                  : user.is_active
                                    ? 'Заблокировать'
                                    : 'Разблокировать'}
                              </button>
                              {currentAdmin?.role === 'superadmin' && user.role !== 'superadmin' && user.id !== currentAdmin.id && (
                                <button
                                  className="admin-action is-role"
                                  type="button"
                                  disabled={busyUserId === user.id || (!user.is_active && user.role === 'user')}
                                  onClick={() => void handleUserRole(user)}
                                >
                                  {user.role === 'admin' ? 'Снять права' : 'Назначить админом'}
                                </button>
                              )}
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              <div className="admin-pagination">
                <span>Страница {usersPage.page} из {totalPages}</span>
                <div>
                  <button
                    type="button"
                    disabled={usersPage.page <= 1 || isUsersLoading}
                    onClick={() => void loadUsers(query, usersPage.page - 1)}
                  >
                    Назад
                  </button>
                  <button
                    type="button"
                    disabled={usersPage.page >= totalPages || isUsersLoading}
                    onClick={() => void loadUsers(query, usersPage.page + 1)}
                  >
                    Далее
                  </button>
                </div>
              </div>
            </section>
          </>
        )}
      </main>

      <footer className="admin-footer">
        <span>© {CURRENT_YEAR} JOBSWI</span>
        <Link to="/profile">Вернуться в профиль ↗</Link>
      </footer>
    </div>
  )
}

export default AdminPage
