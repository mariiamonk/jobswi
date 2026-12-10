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
  last_login_at: string | null
}

type AdminStats = {
  total_users: number
  active_users: number
  blocked_users: number
  registrations_last_7_days: number
  users_logged_in_last_7_days: number
  total_vacancies: number
  open_vacancies: number
  closed_vacancies: number
  unknown_vacancies: number
  hidden_vacancies: number
  total_searches: number
}

type AdminVacancy = {
  id: number
  source: string
  external_id: string
  name: string
  url: string
  employer_name: string | null
  area_name: string | null
  salary_from: number | null
  salary_to: number | null
  salary_currency: string | null
  experience: string | null
  is_open: boolean | null
  is_hidden: boolean
  published_at: string | null
  fetched_at: string
  created_at: string
}

type AdminAuditLog = {
  id: number
  actor_email: string
  actor_role: string
  action: string
  target_type: string
  target_id: string | null
  target_label: string | null
  created_at: string
}

type PageResponse<T> = {
  items: T[]
  total: number
  page: number
  per_page: number
}

type AdminTab = 'users' | 'vacancies' | 'logs'

const CURRENT_YEAR = new Date().getFullYear()

const emptyStats: AdminStats = {
  total_users: 0,
  active_users: 0,
  blocked_users: 0,
  registrations_last_7_days: 0,
  users_logged_in_last_7_days: 0,
  total_vacancies: 0,
  open_vacancies: 0,
  closed_vacancies: 0,
  unknown_vacancies: 0,
  hidden_vacancies: 0,
  total_searches: 0,
}

function formatDate(value: string | null | undefined) {
  if (!value) return 'Нет данных'
  return new Intl.DateTimeFormat('ru-RU', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  }).format(new Date(value))
}

function formatDateTime(value: string | null | undefined) {
  if (!value) return 'Ещё не входил'
  return new Intl.DateTimeFormat('ru-RU', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  }).format(new Date(value))
}

function vacancyStatus(vacancy: AdminVacancy) {
  if (vacancy.is_hidden) return 'Скрыта'
  if (vacancy.is_open === true) return 'Актуальна'
  if (vacancy.is_open === false) return 'Закрыта'
  return 'Не проверена'
}

function auditActionLabel(action: string) {
  const labels: Record<string, string> = {
    user_blocked: 'Заблокировал пользователя',
    user_unblocked: 'Разблокировал пользователя',
    admin_promoted: 'Назначил администратора',
    admin_demoted: 'Снял права администратора',
    vacancy_hidden: 'Скрыл вакансию',
    vacancy_restored: 'Вернул вакансию в выдачу',
    vacancy_checked: 'Проверил актуальность вакансии',
  }
  return labels[action] || action
}

function roleLabel(role: string) {
  if (role === 'superadmin') return 'Суперадминистратор'
  if (role === 'admin') return 'Администратор'
  return 'Пользователь'
}

function AdminPage() {
  const navigate = useNavigate()

  const [stats, setStats] = useState<AdminStats>(emptyStats)
  const [currentAdmin, setCurrentAdmin] = useState<{ id: number; role: string } | null>(null)

  const [usersPage, setUsersPage] = useState<PageResponse<AdminUser>>({
    items: [],
    total: 0,
    page: 1,
    per_page: 20,
  })
  const [vacanciesPage, setVacanciesPage] = useState<PageResponse<AdminVacancy>>({
    items: [],
    total: 0,
    page: 1,
    per_page: 20,
  })
  const [logsPage, setLogsPage] = useState<PageResponse<AdminAuditLog>>({
    items: [],
    total: 0,
    page: 1,
    per_page: 20,
  })

  const [activeTab, setActiveTab] = useState<AdminTab>('users')
  const [userQuery, setUserQuery] = useState('')
  const [vacancyQuery, setVacancyQuery] = useState('')
  const [vacancyStatusFilter, setVacancyStatusFilter] = useState('all')
  const [isLoading, setIsLoading] = useState(true)
  const [isUsersLoading, setIsUsersLoading] = useState(false)
  const [isVacanciesLoading, setIsVacanciesLoading] = useState(false)
  const [isLogsLoading, setIsLogsLoading] = useState(false)
  const [busyAction, setBusyAction] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  async function loadStats() {
    const response = await apiFetch('/api/v1/admin/dashboard')
    if (!response.ok) {
      throw new Error(await getErrorMessage(response, 'Не удалось обновить статистику.'))
    }
    setStats((await response.json()) as AdminStats)
  }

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
        const [statsResponse, usersResponse, vacanciesResponse, logsResponse] =
          await Promise.all([
            apiFetch('/api/v1/admin/dashboard'),
            apiFetch(`/api/v1/admin/users?${params.toString()}`),
            apiFetch(`/api/v1/admin/vacancies?${params.toString()}`),
            apiFetch(`/api/v1/admin/audit-logs?${params.toString()}`),
          ])

        const responses = [statsResponse, usersResponse, vacanciesResponse, logsResponse]
        if (responses.some(response => response.status === 401)) {
          navigate('/login', { replace: true })
          return
        }
        if (responses.some(response => response.status === 403)) {
          navigate('/profile', { replace: true })
          return
        }

        const failedResponse = responses.find(response => !response.ok)
        if (failedResponse) {
          throw new Error(
            await getErrorMessage(failedResponse, 'Не удалось загрузить данные панели.'),
          )
        }

        const [statsData, usersData, vacanciesData, logsData] = await Promise.all([
          statsResponse.json() as Promise<AdminStats>,
          usersResponse.json() as Promise<PageResponse<AdminUser>>,
          vacanciesResponse.json() as Promise<PageResponse<AdminVacancy>>,
          logsResponse.json() as Promise<PageResponse<AdminAuditLog>>,
        ])

        if (cancelled) return
        setStats(statsData)
        setUsersPage(usersData)
        setVacanciesPage(vacanciesData)
        setLogsPage(logsData)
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
        throw new Error(await getErrorMessage(response, 'Не удалось загрузить пользователей.'))
      }
      setUsersPage((await response.json()) as PageResponse<AdminUser>)
    } catch (loadError) {
      setError(loadError instanceof Error ? loadError.message : 'Не удалось загрузить пользователей.')
    } finally {
      setIsUsersLoading(false)
    }
  }

  async function loadVacancies(search: string, statusFilter: string, page: number) {
    setIsVacanciesLoading(true)
    setError(null)

    try {
      const params = new URLSearchParams({
        page: String(page),
        per_page: String(vacanciesPage.per_page),
        status: statusFilter,
      })
      if (search.trim()) params.set('q', search.trim())

      const response = await apiFetch(`/api/v1/admin/vacancies?${params.toString()}`)
      if (response.status === 401) {
        navigate('/login', { replace: true })
        return
      }
      if (response.status === 403) {
        navigate('/profile', { replace: true })
        return
      }
      if (!response.ok) {
        throw new Error(await getErrorMessage(response, 'Не удалось загрузить вакансии.'))
      }
      setVacanciesPage((await response.json()) as PageResponse<AdminVacancy>)
    } catch (loadError) {
      setError(loadError instanceof Error ? loadError.message : 'Не удалось загрузить вакансии.')
    } finally {
      setIsVacanciesLoading(false)
    }
  }

  async function loadLogs(page: number) {
    setIsLogsLoading(true)
    setError(null)

    try {
      const params = new URLSearchParams({
        page: String(page),
        per_page: String(logsPage.per_page),
      })
      const response = await apiFetch(`/api/v1/admin/audit-logs?${params.toString()}`)
      if (response.status === 401) {
        navigate('/login', { replace: true })
        return
      }
      if (response.status === 403) {
        navigate('/profile', { replace: true })
        return
      }
      if (!response.ok) {
        throw new Error(await getErrorMessage(response, 'Не удалось загрузить журнал действий.'))
      }
      setLogsPage((await response.json()) as PageResponse<AdminAuditLog>)
    } catch (loadError) {
      setError(loadError instanceof Error ? loadError.message : 'Не удалось загрузить журнал действий.')
    } finally {
      setIsLogsLoading(false)
    }
  }

  async function handleUserSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    await loadUsers(userQuery, 1)
  }

  async function handleVacancySearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    await loadVacancies(vacancyQuery, vacancyStatusFilter, 1)
  }

  async function handleUserStatus(user: AdminUser) {
    const nextIsActive = !user.is_active
    setBusyAction(`user-${user.id}`)
    setError(null)
    setNotice(null)

    try {
      const response = await apiFetch(`/api/v1/admin/users/${user.id}/status`, {
        method: 'PATCH',
        body: JSON.stringify({ is_active: nextIsActive }),
      })
      if (!response.ok) {
        throw new Error(await getErrorMessage(response, 'Не удалось изменить статус аккаунта.'))
      }

      const updatedUser = (await response.json()) as AdminUser
      setUsersPage(current => ({
        ...current,
        items: current.items.map(item => item.id === updatedUser.id ? updatedUser : item),
      }))
      await loadStats()
      await loadLogs(1)
      setNotice(nextIsActive
        ? `Доступ для ${user.email} восстановлен.`
        : `Аккаунт ${user.email} заблокирован.`)
    } catch (actionError) {
      setError(actionError instanceof Error ? actionError.message : 'Не удалось изменить статус аккаунта.')
    } finally {
      setBusyAction(null)
    }
  }

  async function handleUserRole(user: AdminUser) {
    const nextRole = user.role === 'admin' ? 'user' : 'admin'
    setBusyAction(`user-${user.id}`)
    setError(null)
    setNotice(null)

    try {
      const response = await apiFetch(`/api/v1/admin/users/${user.id}/role`, {
        method: 'PATCH',
        body: JSON.stringify({ role: nextRole }),
      })
      if (!response.ok) {
        throw new Error(await getErrorMessage(response, 'Не удалось изменить роль пользователя.'))
      }

      const updatedUser = (await response.json()) as AdminUser
      setUsersPage(current => ({
        ...current,
        items: current.items.map(item => item.id === updatedUser.id ? updatedUser : item),
      }))
      await loadLogs(1)
      setNotice(nextRole === 'admin'
        ? `${user.email} теперь администратор.`
        : `Права администратора для ${user.email} сняты.`)
    } catch (actionError) {
      setError(actionError instanceof Error ? actionError.message : 'Не удалось изменить роль пользователя.')
    } finally {
      setBusyAction(null)
    }
  }

  async function handleVacancyAction(vacancy: AdminVacancy, action: 'check' | 'hide' | 'restore') {
    const key = `vacancy-${vacancy.id}`
    setBusyAction(key)
    setError(null)
    setNotice(null)

    try {
      let response: Response
      if (action === 'check') {
        response = await apiFetch(`/api/v1/admin/vacancies/${vacancy.id}/check`, {
          method: 'POST',
        })
      } else if (action === 'hide') {
        response = await apiFetch(`/api/v1/admin/vacancies/${vacancy.id}`, {
          method: 'DELETE',
        })
      } else {
        response = await apiFetch(`/api/v1/admin/vacancies/${vacancy.id}/restore`, {
          method: 'POST',
        })
      }

      if (!response.ok) {
        throw new Error(await getErrorMessage(response, 'Не удалось выполнить действие с вакансией.'))
      }

      const updatedVacancy = (await response.json()) as AdminVacancy
      setVacanciesPage(current => ({
        ...current,
        items: current.items.map(item => item.id === updatedVacancy.id ? updatedVacancy : item),
      }))
      await loadStats()
      setNotice(action === 'check'
        ? `Проверка завершена: ${vacancy.name}.`
        : action === 'hide'
          ? 'Вакансия скрыта из пользовательской выдачи.'
          : 'Вакансия снова доступна пользователям.')
      await loadLogs(1)
    } catch (actionError) {
      setError(actionError instanceof Error ? actionError.message : 'Не удалось выполнить действие с вакансией.')
    } finally {
      setBusyAction(null)
    }
  }

  const usersTotalPages = Math.max(1, Math.ceil(usersPage.total / usersPage.per_page))
  const vacanciesTotalPages = Math.max(1, Math.ceil(vacanciesPage.total / vacanciesPage.per_page))
  const logsTotalPages = Math.max(1, Math.ceil(logsPage.total / logsPage.per_page))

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
          <p>Состояние платформы, пользователи и база вакансий.</p>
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
                <small>{stats.active_users} активных · +{stats.registrations_last_7_days} за 7 дней</small>
              </article>
              <article className="admin-stat">
                <span>Заходили за 7 дней</span>
                <strong>{stats.users_logged_in_last_7_days}</strong>
                <small>{stats.blocked_users} заблокировано</small>
              </article>
              <article className="admin-stat">
                <span>Актуальные вакансии</span>
                <strong>{stats.open_vacancies}</strong>
                <small>{stats.closed_vacancies} закрыто · {stats.unknown_vacancies} без проверки</small>
              </article>
              <article className="admin-stat">
                <span>База вакансий</span>
                <strong>{stats.total_vacancies}</strong>
                <small>{stats.hidden_vacancies} скрыто · {stats.total_searches} профилей всего</small>
              </article>
            </section>

            <section className="admin-panel">
              <div className="admin-tabs" role="tablist" aria-label="Разделы администрирования">
                <button
                  className={activeTab === 'users' ? 'is-active' : ''}
                  type="button"
                  role="tab"
                  aria-selected={activeTab === 'users'}
                  onClick={() => setActiveTab('users')}
                >
                  Пользователи <span>{usersPage.total}</span>
                </button>
                <button
                  className={activeTab === 'vacancies' ? 'is-active' : ''}
                  type="button"
                  role="tab"
                  aria-selected={activeTab === 'vacancies'}
                  onClick={() => setActiveTab('vacancies')}
                >
                  Вакансии <span>{stats.total_vacancies}</span>
                </button>
                <button
                  className={activeTab === 'logs' ? 'is-active' : ''}
                  type="button"
                  role="tab"
                  aria-selected={activeTab === 'logs'}
                  onClick={() => setActiveTab('logs')}
                >
                  Журнал действий <span>{logsPage.total}</span>
                </button>
              </div>

              {activeTab === 'users' && (
                <div role="tabpanel">
                  <div className="admin-panel-heading">
                    <div>
                      <p className="admin-section-label">АККАУНТЫ</p>
                      <h2>Пользователи</h2>
                      <p className="admin-section-description">
                        Последний вход показывает дату последней успешной авторизации.
                      </p>
                    </div>
                    <span className="admin-total">Всего: {usersPage.total}</span>
                  </div>

                  <form className="admin-search" onSubmit={handleUserSearch}>
                    <input
                      aria-label="Поиск пользователя"
                      placeholder="Имя или электронная почта"
                      value={userQuery}
                      onChange={event => setUserQuery(event.target.value)}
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
                      <table className="admin-table admin-users-table">
                        <thead>
                          <tr>
                            <th>Пользователь</th>
                            <th>Роль</th>
                            <th>Регистрация</th>
                            <th>Последний вход</th>
                            <th>Статус</th>
                            <th>Действия</th>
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
                                  {roleLabel(user.role)}
                                </span>
                              </td>
                              <td>{formatDate(user.created_at)}</td>
                              <td>{formatDateTime(user.last_login_at)}</td>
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
                                    disabled={busyAction === `user-${user.id}` || user.role !== 'user'}
                                    title={user.role !== 'user' ? 'Аккаунты администраторов нельзя блокировать' : undefined}
                                    onClick={() => void handleUserStatus(user)}
                                  >
                                    {busyAction === `user-${user.id}`
                                      ? 'Сохраняем…'
                                      : user.is_active
                                        ? 'Заблокировать'
                                        : 'Разблокировать'}
                                  </button>
                                  {currentAdmin?.role === 'superadmin' && user.role !== 'superadmin' && user.id !== currentAdmin.id && (
                                    <button
                                      className="admin-action is-role"
                                      type="button"
                                      disabled={busyAction === `user-${user.id}` || (!user.is_active && user.role === 'user')}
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
                    <span>Страница {usersPage.page} из {usersTotalPages}</span>
                    <div>
                      <button type="button" disabled={usersPage.page <= 1 || isUsersLoading} onClick={() => void loadUsers(userQuery, usersPage.page - 1)}>Назад</button>
                      <button type="button" disabled={usersPage.page >= usersTotalPages || isUsersLoading} onClick={() => void loadUsers(userQuery, usersPage.page + 1)}>Далее</button>
                    </div>
                  </div>
                </div>
              )}

              {activeTab === 'vacancies' && (
                <div role="tabpanel">
                  <div className="admin-panel-heading">
                    <div>
                      <p className="admin-section-label">БАЗА JOBSWI</p>
                      <h2>Вакансии</h2>
                      <p className="admin-section-description">
                        Статус актуальности берётся из последней проверки HeadHunter.
                      </p>
                    </div>
                    <span className="admin-total">Всего: {vacanciesPage.total}</span>
                  </div>

                  <form className="admin-search admin-vacancy-search" onSubmit={handleVacancySearch}>
                    <input
                      aria-label="Поиск вакансии"
                      placeholder="Название, компания, город или ID вакансии"
                      value={vacancyQuery}
                      onChange={event => setVacancyQuery(event.target.value)}
                    />
                    <select
                      aria-label="Фильтр по актуальности"
                      value={vacancyStatusFilter}
                      onChange={event => {
                        setVacancyStatusFilter(event.target.value)
                        void loadVacancies(vacancyQuery, event.target.value, 1)
                      }}
                    >
                      <option value="all">Все вакансии</option>
                      <option value="open">Актуальные</option>
                      <option value="closed">Закрытые</option>
                      <option value="unknown">Не проверены</option>
                      <option value="hidden">Скрытые</option>
                    </select>
                    <button type="submit" disabled={isVacanciesLoading}>
                      {isVacanciesLoading ? 'Ищем…' : 'Найти'}
                    </button>
                  </form>

                  {isVacanciesLoading ? (
                    <p className="admin-empty">Обновляем список…</p>
                  ) : vacanciesPage.items.length === 0 ? (
                    <p className="admin-empty">Вакансии не найдены.</p>
                  ) : (
                    <div className="admin-table-wrap">
                      <table className="admin-table admin-vacancies-table">
                        <thead>
                          <tr>
                            <th>Вакансия</th>
                            <th>Компания и город</th>
                            <th>Опыт</th>
                            <th>Состояние</th>
                            <th>Последняя проверка</th>
                            <th>Действия</th>
                          </tr>
                        </thead>
                        <tbody>
                          {vacanciesPage.items.map(vacancy => (
                            <tr key={vacancy.id}>
                              <td>
                                <strong>{vacancy.name}</strong>
                                <span>ID: {vacancy.external_id} · {vacancy.source}</span>
                                <a href={vacancy.url} target="_blank" rel="noreferrer">Открыть источник ↗</a>
                              </td>
                              <td>
                                <strong>{vacancy.employer_name || 'Компания не указана'}</strong>
                                <span>{vacancy.area_name || 'Город не указан'}</span>
                              </td>
                              <td>{vacancy.experience || 'Не указан'}</td>
                              <td>
                                <span className={`admin-status ${
                                  vacancy.is_hidden ? 'is-hidden' :
                                    vacancy.is_open === true ? 'is-active' :
                                      vacancy.is_open === false ? 'is-blocked' : 'is-unknown'
                                }`}>
                                  {vacancyStatus(vacancy)}
                                </span>
                              </td>
                              <td>{formatDateTime(vacancy.fetched_at)}</td>
                              <td>
                                <div className="admin-row-actions admin-vacancy-actions">
                                  <button
                                    className="admin-action"
                                    type="button"
                                    disabled={busyAction === `vacancy-${vacancy.id}` || vacancy.source !== 'hh'}
                                    onClick={() => void handleVacancyAction(vacancy, 'check')}
                                  >
                                    {busyAction === `vacancy-${vacancy.id}` ? 'Проверяем…' : 'Проверить'}
                                  </button>
                                  {vacancy.is_hidden ? (
                                    <button
                                      className="admin-action is-restore"
                                      type="button"
                                      disabled={busyAction === `vacancy-${vacancy.id}`}
                                      onClick={() => void handleVacancyAction(vacancy, 'restore')}
                                    >
                                      Вернуть
                                    </button>
                                  ) : (
                                    <button
                                      className="admin-action is-danger"
                                      type="button"
                                      disabled={busyAction === `vacancy-${vacancy.id}`}
                                      onClick={() => void handleVacancyAction(vacancy, 'hide')}
                                    >
                                      Скрыть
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
                    <span>Страница {vacanciesPage.page} из {vacanciesTotalPages}</span>
                    <div>
                      <button type="button" disabled={vacanciesPage.page <= 1 || isVacanciesLoading} onClick={() => void loadVacancies(vacancyQuery, vacancyStatusFilter, vacanciesPage.page - 1)}>Назад</button>
                      <button type="button" disabled={vacanciesPage.page >= vacanciesTotalPages || isVacanciesLoading} onClick={() => void loadVacancies(vacancyQuery, vacancyStatusFilter, vacanciesPage.page + 1)}>Далее</button>
                    </div>
                  </div>
                </div>
              )}

              {activeTab === 'logs' && (
                <div role="tabpanel">
                  <div className="admin-panel-heading">
                    <div>
                      <p className="admin-section-label">КОНТРОЛЬ ДОСТУПА</p>
                      <h2>Журнал действий</h2>
                      <p className="admin-section-description">
                        Здесь сохраняются действия администраторов и суперадминистратора.
                      </p>
                    </div>
                    <span className="admin-total">Записей: {logsPage.total}</span>
                  </div>

                  {isLogsLoading ? (
                    <p className="admin-empty">Загружаем журнал…</p>
                  ) : logsPage.items.length === 0 ? (
                    <p className="admin-empty">Административных действий пока не было.</p>
                  ) : (
                    <div className="admin-table-wrap">
                      <table className="admin-table admin-logs-table">
                        <thead>
                          <tr>
                            <th>Дата и время</th>
                            <th>Кто выполнил</th>
                            <th>Действие</th>
                            <th>Объект</th>
                          </tr>
                        </thead>
                        <tbody>
                          {logsPage.items.map(log => (
                            <tr key={log.id}>
                              <td>{formatDateTime(log.created_at)}</td>
                              <td>
                                <strong>{log.actor_email}</strong>
                                <span>{roleLabel(log.actor_role)}</span>
                              </td>
                              <td>{auditActionLabel(log.action)}</td>
                              <td>
                                <strong>{log.target_label || '—'}</strong>
                                <span>{log.target_type === 'user' ? 'Пользователь' : 'Вакансия'}{log.target_id ? ` · ID ${log.target_id}` : ''}</span>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}

                  <div className="admin-pagination">
                    <span>Страница {logsPage.page} из {logsTotalPages}</span>
                    <div>
                      <button type="button" disabled={logsPage.page <= 1 || isLogsLoading} onClick={() => void loadLogs(logsPage.page - 1)}>Назад</button>
                      <button type="button" disabled={logsPage.page >= logsTotalPages || isLogsLoading} onClick={() => void loadLogs(logsPage.page + 1)}>Далее</button>
                    </div>
                  </div>
                </div>
              )}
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
