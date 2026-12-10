import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { apiFetch, getErrorMessage } from '../api/client'
import './FavoritesPage.css'

const statusLabels = {
  saved: 'Сохранена',
  planned: 'Планирую откликнуться',
  applied: 'Отклик отправлен',
  waiting: 'Жду ответа',
  interview: 'Собеседование',
  rejected: 'Отказ',
  offer: 'Оффер',
}

type FavoriteStatus = keyof typeof statusLabels

type Favorite = {
  id: number
  name: string
  employer_name: string | null
  area_name: string | null
  url: string
  salary_from: number | null
  salary_to: number | null
  salary_currency: string | null
  salary_gross: boolean | null
  experience: string | null
  is_open: boolean | null
  status: FavoriteStatus
  saved_at: string
}

const experienceLabels: Record<string, string> = {
  noExperience: 'Без опыта',
  between1And3: 'От 1 года до 3 лет',
  between3And6: 'От 3 до 6 лет',
  moreThan6: 'Более 6 лет',
}

function formatSalary(job: Favorite) {
  const from = job.salary_from
  const to = job.salary_to
  if (from === null && to === null) return 'Зарплата не указана'
  const currency = ['RUR', 'RUB'].includes(job.salary_currency ?? '')
    ? '₽' : job.salary_currency ?? ''
  const format = (amount: number) => amount.toLocaleString('ru-RU')
  if (from !== null && to !== null) return `${format(from)}–${format(to)} ${currency}`.trim()
  if (from !== null) return `от ${format(from)} ${currency}`.trim()
  return `до ${format(to!)} ${currency}`.trim()
}

function safeUrl(url: string) {
  try {
    const parsed = new URL(url)
    return ['https:', 'http:'].includes(parsed.protocol) ? url : undefined
  } catch {
    return undefined
  }
}

function Icon({ name }: { name: 'briefcase' | 'trash' | 'search' | 'arrow' | 'bookmark' }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7"
      strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {name === 'briefcase' && <><rect x="3" y="7" width="18" height="14" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M3 13h18M10 13v2h4v-2"/></>}
      {name === 'trash' && <><path d="M3 6h18M8 6V3h8v3M5 6l1 15h12l1-15M10 10v7M14 10v7"/></>}
      {name === 'search' && <><circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/></>}
      {name === 'arrow' && <path d="M6 18 18 6M8 6h10v10"/>}
      {name === 'bookmark' && <path d="M6 3h12v18l-6-4-6 4z"/>}
    </svg>
  )
}

export default function FavoritesPage() {
  const navigate = useNavigate()
  const [jobs, setJobs] = useState<Favorite[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [query, setQuery] = useState('')
  const [filter, setFilter] = useState<FavoriteStatus | 'all'>('all')
  const [pending, setPending] = useState<number | null>(null)
  const [confirmId, setConfirmId] = useState<number | null>(null)
  const [notice, setNotice] = useState<{ text: string; error: boolean } | null>(null)
  const [reload, setReload] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    async function loadFavorites() {
      setLoading(true)
      setError('')
      try {
        const response = await apiFetch('/api/v1/vacancies/favorites', { signal: controller.signal })
        if (controller.signal.aborted) return
        if (response.status === 401) {
          navigate('/login', { replace: true })
          return
        }
        if (!response.ok) throw new Error(await getErrorMessage(response, 'Не удалось загрузить избранное'))
        const data = await response.json() as { items: Favorite[] }
        if (!controller.signal.aborted) setJobs(data.items)
      } catch (err) {
        if (!controller.signal.aborted) setError(err instanceof Error ? err.message : 'Ошибка загрузки')
      } finally {
        if (!controller.signal.aborted) setLoading(false)
      }
    }
    void loadFavorites()
    return () => controller.abort()
  }, [navigate, reload])

  useEffect(() => {
    if (!notice) return
    const timer = window.setTimeout(() => setNotice(null), 5000)
    return () => window.clearTimeout(timer)
  }, [notice])

  async function changeStatus(id: number, status: FavoriteStatus) {
    if (pending !== null) return
    setPending(id)
    try {
      const response = await apiFetch(`/api/v1/vacancies/favorites/${id}`, {
        method: 'PATCH', body: JSON.stringify({ status }),
      })
      if (response.status === 401) { navigate('/login', { replace: true }); return }
      if (!response.ok) throw new Error(await getErrorMessage(response, 'Не удалось изменить статус'))
      const data = await response.json() as { status: FavoriteStatus }
      setJobs(previous => previous.map(job => job.id === id ? { ...job, status: data.status } : job))
      setNotice({ text: 'Статус обновлён', error: false })
    } catch (err) {
      setNotice({ text: err instanceof Error ? err.message : 'Ошибка сохранения', error: true })
    } finally { setPending(null) }
  }

  async function removeFavorite(id: number) {
    if (pending !== null) return
    setPending(id)
    try {
      const response = await apiFetch(`/api/v1/vacancies/favorites/${id}`, { method: 'DELETE' })
      if (response.status === 401) { navigate('/login', { replace: true }); return }
      if (!response.ok) throw new Error(await getErrorMessage(response, 'Не удалось удалить вакансию'))
      setJobs(previous => previous.filter(job => job.id !== id))
      setConfirmId(null)
      setNotice({ text: 'Вакансия удалена из избранного', error: false })
    } catch (err) {
      setNotice({ text: err instanceof Error ? err.message : 'Ошибка удаления', error: true })
    } finally { setPending(null) }
  }

  const filtered = jobs.filter(job => {
    const text = `${job.name} ${job.employer_name ?? ''}`.toLowerCase()
    return (filter === 'all' || job.status === filter) && text.includes(query.trim().toLowerCase())
  })
  const count = (status: FavoriteStatus) => jobs.filter(job => job.status === status).length
  const stats = [
    { label: 'Все сохранённые', value: jobs.length, filter: 'all' as const },
    { label: 'Отклик отправлен', value: count('applied'), filter: 'applied' as const },
    { label: 'Жду ответа', value: count('waiting'), filter: 'waiting' as const },
    { label: 'Собеседования', value: count('interview'), filter: 'interview' as const },
  ]

  return (
    <div className="favorites-page">
      <header className="favorites-header">
        <Link to="/" className="favorites-brand" aria-label="Jobswi, главная">job<span>swi</span></Link>
        <nav aria-label="Навигация">
          <Link to="/profile">Профиль</Link>
          <Link to="/search">Поиск</Link>
          <Link to="/favorites" aria-current="page">Избранное</Link>
        </nav>
      </header>
      <main className="favorites-main">
        <div className="favorites-heading">
          <div>
            <h1>Мои <span>вакансии</span></h1>
            <p>Сохраняй интересные предложения и отслеживай отклики.</p>
          </div>
          <Link className="favorites-primary" to="/search">К поиску вакансий <Icon name="arrow"/></Link>
        </div>
        {!loading && !error && <>
          <div className="favorites-stats">
            {stats.map(stat => (
              <button key={stat.filter} type="button" aria-pressed={filter === stat.filter}
                onClick={() => setFilter(stat.filter)}>
                <strong>{stat.value}</strong><span>{stat.label}</span>
              </button>
            ))}
          </div>
          <section className="favorites-toolbar" aria-label="Фильтры">
            <label className="favorites-query"><Icon name="search"/>
              <input aria-label="Поиск по названию или компании" placeholder="Название вакансии или компания"
                value={query} onChange={event => setQuery(event.target.value)}/>
            </label>
            <label className="favorites-filter">Статус
              <select value={filter} onChange={event => setFilter(event.target.value as FavoriteStatus | 'all')}>
                <option value="all">Все статусы</option>
                {Object.entries(statusLabels).map(([id, label]) => <option key={id} value={id}>{label}</option>)}
              </select>
            </label>
            <span className="favorites-count">Найдено: {filtered.length}</span>
          </section>
          <div className="favorites-list">
            {filtered.map(job => (
              <article className="favorite-card" key={job.id}>
                <div className="favorite-summary">
                  <div className="favorite-icon"><Icon name="briefcase"/></div>
                  <div className="favorite-info">
                    <h2>{job.name}</h2>
                    <p>{[job.employer_name, job.area_name].filter(Boolean).join(' · ') || 'Работодатель не указан'}</p>
                    <strong className="favorite-salary">{formatSalary(job)}</strong>
                    {(job.experience || job.is_open === false) && <p className="favorite-meta">
                      {job.experience && (experienceLabels[job.experience] ?? job.experience)}
                      {job.is_open === false && <span className="favorite-closed">Неактивна по данным базы</span>}
                    </p>}
                  </div>
                </div>
                <div className="favorite-actions">
                  <label>Статус отклика
                    <select className={`favorite-status status-${job.status}`} value={job.status} disabled={pending !== null}
                      onChange={event => void changeStatus(job.id, event.target.value as FavoriteStatus)}>
                      {Object.entries(statusLabels).map(([id, label]) => <option key={id} value={id}>{label}</option>)}
                    </select>
                  </label>
                  <div className="favorite-links">
                    {safeUrl(job.url) && <a href={safeUrl(job.url)} target="_blank" rel="noopener noreferrer">Открыть на HH.ru <Icon name="arrow"/></a>}
                    <button className="favorite-remove" type="button" title="Удалить из избранного" aria-label={`Удалить ${job.name}`} disabled={pending !== null}
                      onClick={() => setConfirmId(job.id)}><Icon name="trash"/></button>
                  </div>
                  {confirmId === job.id && <div className="favorite-confirm">
                    <p>Удалить из избранного?</p>
                    <button type="button" disabled={pending !== null} onClick={() => void removeFavorite(job.id)}>Удалить</button>
                    <button type="button" disabled={pending !== null} onClick={() => setConfirmId(null)}>Отмена</button>
                  </div>}
                </div>
              </article>
            ))}
          </div>
          {filtered.length === 0 && <div className="favorites-empty">
            <Icon name="bookmark"/>
            <h2>{jobs.length ? 'Ничего не найдено' : 'Пока нет сохранённых вакансий'}</h2>
            <p>{jobs.length ? 'Попробуй изменить фильтр или поисковую строку.' : 'Сохрани интересную вакансию в ленте, и она появится здесь.'}</p>
            {jobs.length ? <button className="favorites-primary" onClick={() => { setQuery(''); setFilter('all') }}>Сбросить фильтры</button>
              : <Link className="favorites-primary" to="/search">Перейти к поиску</Link>}
          </div>}
        </>}
        {loading && <p className="favorites-empty" role="status">Загружаем избранное…</p>}
        {!loading && error && <div className="favorites-empty" role="alert"><h2>Не удалось загрузить избранное</h2><p>{error}</p><button className="favorites-primary" onClick={() => setReload(value => value + 1)}>Повторить</button></div>}
      </main>
      {notice && <div className={`favorites-toast ${notice.error ? 'is-error' : ''}`} role={notice.error ? 'alert' : 'status'}>
        <span>{notice.text}</span><button aria-label="Закрыть уведомление" onClick={() => setNotice(null)}>×</button>
      </div>}
    </div>
  )
}
