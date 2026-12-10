import { useEffect, useRef, useState, type FormEvent, type PointerEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { apiFetch, getErrorMessage } from '../api/client'
import './SearchPage.css'

type SearchProfile = {
  id: number
  name: string | null
  position: string
  is_active: boolean
}

type VacancyCard = {
  id: number
  name: string
  url: string
  employer_name: string | null
  area_name: string | null
  salary_from: number | null
  salary_to: number | null
  salary_currency: string | null
  salary_gross: boolean | null
  salary_mode: string | null
  experience: string | null
  employment: string | null
  schedule: string | null
  work_formats: { id: string; name: string }[]
  metro_stations: { station_id: string; station_name: string; hex_color?: string }[]
  key_skills: string[]
  description: string | null
  requirements: string
  responsibilities: string
  match_score: number | null
  matched_criteria: string[]
}

type Feed = { items: VacancyCard[]; has_more: boolean }
type Decision = 'saved' | 'skipped'

const criterionLabels: Record<string, string> = {
  metro: 'Станции метро',
  skills: 'Навыки',
  salary: 'Зарплата',
  experience: 'Опыт работы',
  work_format: 'Формат работы',
  schedule: 'График работы',
  employment: 'Тип занятости',
}

const previewProfiles: SearchProfile[] = [
  { id: 1, name: 'Стажировка в IT', position: 'Data Scientist', is_active: true },
]

const previewCards: VacancyCard[] = [
  {
    id: 1,
    name: 'Junior Data Scientist',
    url: '',
    employer_name: 'Технологическая компания',
    area_name: 'Москва',
    salary_from: 100000,
    salary_to: 140000,
    salary_currency: 'RUR',
    salary_gross: null,
    salary_mode: 'MONTH',
    experience: 'Без опыта',
    employment: null,
    schedule: null,
    work_formats: [{ id: 'HYBRID', name: 'Гибрид' }],
    metro_stations: [{ station_id: 'demo-1', station_name: 'Каширская' }],
    key_skills: ['Python', 'SQL', 'Pandas'],
    description: 'Анализ данных, разработка моделей машинного обучения и участие в исследовательских проектах.',
    requirements: '',
    responsibilities: '',
    match_score: 92,
    matched_criteria: ['metro', 'skills'],
  },
]
previewCards.push({
  ...previewCards[0],
  id: 2,
  name: 'Junior Data Analyst',
  employer_name: 'Продуктовая команда',
  salary_from: 80000,
  salary_to: 110000,
  key_skills: ['SQL', 'Python', 'Excel'],
  metro_stations: [{ station_id: 'demo-2', station_name: 'Динамо' }],
  description: 'Анализ продуктовых метрик и подготовка отчётов.',
  match_score: 87,
})

// Небольшие SVG-иконки, без дополнительных зависимостей.
type IconName = 'briefcase' | 'pin' | 'laptop' | 'close' | 'heart' | 'arrow'

function Icon({ name }: { name: IconName }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
      strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"
      aria-hidden="true">
      {name === 'briefcase' && <><rect x="3" y="7" width="18" height="14" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M3 13h18M10 13v2h4v-2"/></>}
      {name === 'pin' && <><path d="M20 10c0 6-8 12-8 12S4 16 4 10a8 8 0 1 1 16 0Z"/><circle cx="12" cy="10" r="2.5"/></>}
      {name === 'laptop' && <><rect x="4" y="4" width="16" height="12" rx="1.5"/><path d="m4 16-2 4h20l-2-4"/></>}
      {name === 'close' && <path d="m6 6 12 12M18 6 6 18"/>}
      {name === 'heart' && <path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78L12 21.23l8.84-8.84a5.5 5.5 0 0 0 0-7.78Z"/>}
      {name === 'arrow' && <path d="M7 17 17 7M7 7h10v10"/>}
    </svg>
  )
}

function formatSalary(card: VacancyCard) {
  const { salary_from: from, salary_to: to, salary_currency: currency } = card
  const format = (number: number) => number.toLocaleString('ru-RU')
  const unit = currency === 'RUR' || currency === 'RUB' ? '₽' : (currency ?? '')
  if (from === null && to === null) return 'Зарплата не указана'
  if (from !== null && to !== null) return `${format(from)}–${format(to)} ${unit}`
  if (from !== null) return `от ${format(from)} ${unit}`
  return `до ${format(to!)} ${unit}`
}

export default function SearchPage() {
  const navigate = useNavigate()
  const preview = new URLSearchParams(window.location.search).get('preview') === '1'
  const previewSeen = useRef<number[]>([])
  const [profiles, setProfiles] = useState<SearchProfile[]>([])
  const [profileId, setProfileId] = useState('')
  const [salaryMin, setSalaryMin] = useState(preview ? '80000' : '')
  const [salaryMax, setSalaryMax] = useState('')
  const [filters, setFilters] = useState({ profile: '', min: '', max: '', version: 0 })
  const [cards, setCards] = useState<VacancyCard[]>([])
  const [page, setPage] = useState(0)
  const [hasMore, setHasMore] = useState(false)
  const [loadingProfiles, setLoadingProfiles] = useState(true)
  const [loading, setLoading] = useState(false)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [offset, setOffset] = useState(0)
  const [dragging, setDragging] = useState(false)
  const dragStart = useRef<number | null>(null)
  const requestPending = useRef(false)
  const card = cards[0]
  const activeProfile = profiles.find((item) => String(item.id) === filters.profile)
  const matchedLabels = (card?.matched_criteria ?? []).map((item) => criterionLabels[item] ?? item)
  const [reviewed, setReviewed] = useState(0)
  const [savedCount, setSavedCount] = useState(0)

  function recordDecision(decision: Decision) {
    setReviewed((count) => count + 1)
    if (decision === 'saved') setSavedCount((count) => count + 1)
  }

  useEffect(() => {
    if (preview) {
      setProfiles(previewProfiles)
      setProfileId('1')
      setFilters({ profile: '1', min: '80000', max: '', version: 0 })
      setLoadingProfiles(false)
      return
    }
    const controller = new AbortController()
    async function loadProfiles() {
      try {
        const response = await apiFetch('/api/v1/search-preferences', { signal: controller.signal })
        if (response.status === 401) {
          navigate('/login', { replace: true })
          return
        }
        if (!response.ok) throw new Error(await getErrorMessage(response, 'Не удалось загрузить поиски.'))
        const data = (await response.json() as SearchProfile[]).filter((item) => item.is_active)
        if (controller.signal.aborted) return
        setProfiles(data)
        if (data.length) {
          const first = String(data[0].id)
          setProfileId(first)
          setFilters({ profile: first, min: '', max: '', version: 0 })
        }
      } catch (reason) {
        if (!controller.signal.aborted) setError(reason instanceof Error ? reason.message : 'Ошибка загрузки.')
      } finally {
        if (!controller.signal.aborted) setLoadingProfiles(false)
      }
    }
    void loadProfiles()
    return () => controller.abort()
  }, [navigate, preview])

  useEffect(() => {
    if (!filters.profile) return
    if (preview) {
      const available = previewCards.filter((item) =>
        !previewSeen.current.includes(item.id) &&
        (!filters.min || (item.salary_to ?? item.salary_from ?? 0) >= Number(filters.min)) &&
        (!filters.max || (item.salary_from ?? item.salary_to ?? 0) <= Number(filters.max)),
      )
      setCards(available)
      setHasMore(false)
      setLoading(false)
      setError('')
      return
    }
    const controller = new AbortController()
    async function loadFeed() {
      setLoading(true)
      setError('')
      setCards([])
      const params = new URLSearchParams({ preference_id: filters.profile, page: String(page), per_page: '20' })
      if (filters.min) params.set('salary_min', filters.min)
      if (filters.max) params.set('salary_max', filters.max)
      try {
        const response = await apiFetch(`/api/v1/vacancies/feed?${params}`, { signal: controller.signal })
        if (response.status === 401) {
          navigate('/login', { replace: true })
          return
        }
        if (!response.ok) throw new Error(await getErrorMessage(response, 'Не удалось загрузить вакансии.'))
        const data = await response.json() as Feed
        if (!controller.signal.aborted) {
          setCards(data.items)
          setHasMore(data.has_more)
        }
      } catch (reason) {
        if (!controller.signal.aborted) {
          setError(reason instanceof Error ? reason.message : 'Ошибка загрузки вакансий.')
          setHasMore(false)
        }
      } finally {
        if (!controller.signal.aborted) setLoading(false)
      }
    }
    void loadFeed()
    return () => controller.abort()
  }, [filters, page, navigate, preview])

  useEffect(() => {
    if (!notice) return
    const timer = window.setTimeout(() => setNotice(''), 3500)
    return () => window.clearTimeout(timer)
  }, [notice])

  function applyFilters(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (salaryMin && salaryMax && Number(salaryMin) > Number(salaryMax)) {
      setError('Минимальная зарплата не может быть больше максимальной.')
      return
    }
    setPage(0)
    setFilters((previous) => ({ profile: profileId, min: salaryMin, max: salaryMax, version: previous.version + 1 }))
  }

  async function decide(decision: Decision) {
    if (!card || requestPending.current) return
    requestPending.current = true
    setSaving(true)
    setError('')
    setOffset(decision === 'saved' ? 180 : -180)
    try {
      if (preview) {
        previewSeen.current.push(card.id)
        recordDecision(decision)
        setCards((current) => current.filter((item) => item.id !== card.id))
        setNotice(decision === 'saved' ? 'Демо: вакансия сохранена.' : 'Демо: вакансия пропущена.')
        return
      }
      const response = await apiFetch(`/api/v1/vacancies/${card.id}/decision`, {
        method: 'PUT', body: JSON.stringify({ decision }),
      })
      if (!response.ok) throw new Error(await getErrorMessage(response, 'Не удалось сохранить действие.'))
      recordDecision(decision)
      setCards((current) => current.filter((item) => item.id !== card.id))
      setNotice(decision === 'saved' ? 'Вакансия добавлена в избранное.' : 'Вакансия пропущена.')
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Не удалось сохранить действие.')
    } finally {
      setOffset(0)
      setSaving(false)
      requestPending.current = false
    }
  }

  function startDrag(event: PointerEvent<HTMLElement>) {
    if (saving || !event.isPrimary || event.button !== 0 || (event.target as Element).closest('a, button')) return
    dragStart.current = event.clientX
    event.currentTarget.setPointerCapture(event.pointerId)
    setDragging(true)
  }

  function endDrag(event: PointerEvent<HTMLElement>) {
    if (dragStart.current === null) return
    const distance = event.clientX - dragStart.current
    dragStart.current = null
    setDragging(false)
    if (distance > 95) void decide('saved')
    else if (distance < -95) void decide('skipped')
    else setOffset(0)
  }

  return (
    <div className="jobs-feed">
      <header className="feed-header">
        <Link to="/" className="feed-brand" aria-label="Jobswi, главная">job<span>swi</span></Link>
        <nav aria-label="Навигация">
          <Link to="/profile">Профиль</Link>
          <Link to={preview ? '/search?preview=1' : '/search'} aria-current="page">Поиск</Link>
          <span className="feed-nav-disabled" title="Страница появится на следующем этапе" aria-disabled="true">Избранное</span>
        </nav>
      </header>

      <main className="feed-main" aria-label="Поиск вакансий">
        <form className="feed-filters" onSubmit={applyFilters}>
          <label>Мой поиск
            <select value={profileId} onChange={(event) => setProfileId(event.target.value)} disabled={loadingProfiles || loading || saving}>
              {!profiles.length && <option value="">Нет активных поисков</option>}
              {profiles.map((profile) => (
                <option key={profile.id} value={profile.id}>{profile.name || profile.position}</option>
              ))}
            </select>
          </label>
          <label>Зарплата от, ₽
            <input type="number" min="0" step="1" placeholder="Не важно" value={salaryMin} onChange={(event) => setSalaryMin(event.target.value)} disabled={saving}/>
          </label>
          <label>до, ₽
            <input aria-label="Зарплата до, рублей" type="number" min="0" step="1" placeholder="Не важно" value={salaryMax} onChange={(event) => setSalaryMax(event.target.value)} disabled={saving}/>
          </label>
          <button type="submit" disabled={!profileId || loading || saving}>Применить</button>
        </form>

        {error && <p className="feed-error" role="alert">{error}</p>}

        {loading || loadingProfiles ? (
          <div className="feed-empty" role="status">Ищем подходящие вакансии…</div>
        ) : card ? (
          <div className="feed-workspace">
          <div className="feed-deck">
            <article
              key={card.id}
              className={`feed-card${dragging ? ' is-dragging' : ''}`}
              style={{ transform: `translateX(${offset}px) rotate(${offset / 35}deg)` }}
              onPointerDown={startDrag}
              onPointerMove={(event) => {
                if (dragStart.current !== null) setOffset(event.clientX - dragStart.current)
              }}
              onPointerUp={endDrag}
              onPointerCancel={() => { dragStart.current = null; setDragging(false); setOffset(0) }}
            >
              <div className="feed-card-top">
                <span className="feed-symbol"><Icon name="briefcase"/></span>
                <div className="feed-card-title">
                  <h1>{card.name}</h1>
                  <p>{[card.employer_name, card.area_name].filter(Boolean).join(' · ') || 'HeadHunter'}</p>
                  <div className="feed-salary">
                    <strong>{formatSalary(card)}</strong>
                    {(card.salary_from !== null || card.salary_to !== null) && (
                      <small>{[card.salary_gross === true ? 'До вычета налогов' : card.salary_gross === false ? 'На руки' : '', card.salary_mode && card.salary_mode !== 'MONTH' ? `Период: ${card.salary_mode}` : ''].filter(Boolean).join(' · ')}</small>
                    )}
                  </div>
                </div>
                <div className="feed-match" title="Оценка соответствия по доступным данным вакансии">
                  <div className="feed-match-ring">
                    <svg viewBox="0 0 80 80" aria-hidden="true">
                      <circle cx="40" cy="40" r="35" fill="none" stroke="rgba(180, 118, 80, .20)" strokeWidth="5"/>
                      {card.match_score !== null && <circle cx="40" cy="40" r="35" fill="none" stroke="var(--feed-orange)" strokeWidth="5" strokeLinecap="round" pathLength="100" strokeDasharray={`${Math.max(0, Math.min(100, card.match_score))} 100`} transform="rotate(-90 40 40)"/>}
                    </svg>
                    <strong>{card.match_score === null ? '—' : `${card.match_score}%`}</strong>
                  </div>
                  <small>Совпадение</small>
                </div>
              </div>

              <div className="feed-meta">
                {card.metro_stations.length > 0 && <span><Icon name="pin"/>{[...new Set(card.metro_stations.map((station) => station.station_name))].join(', ')}</span>}
                {card.work_formats.length > 0 && <span><Icon name="laptop"/>{card.work_formats.map((item) => item.name).join(', ')}</span>}
                {card.experience && <span><Icon name="briefcase"/>{card.experience}</span>}
                {card.schedule && <span>{card.schedule}</span>}
                {card.employment && <span>{card.employment}</span>}
              </div>

              {card.key_skills.length > 0 && (
                <div className="feed-skills">
                  {card.key_skills.slice(0, 8).map((skill, index) => <span key={index}>{skill}</span>)}
                </div>
              )}

              <div className="feed-details">
                <h2>О вакансии</h2>
                <p className="feed-description">{card.responsibilities || card.description || card.requirements || 'Подробности доступны на HeadHunter.'}</p>
                {card.requirements && card.requirements !== (card.responsibilities || card.description || card.requirements) && (
                  <>
                    <h2>Требования</h2>
                    <p className="feed-description">{card.requirements}</p>
                  </>
                )}
              </div>
              <div className="feed-card-footer">
                {preview ? <span className="feed-hh-link" title="В демонстрации нет реальной вакансии">Открыть на HH.ru <Icon name="arrow"/></span> : <a className="feed-hh-link" href={card.url} target="_blank" rel="noopener noreferrer">Открыть на HH.ru <Icon name="arrow"/></a>}
              </div>
            </article>

            <div className="feed-actions">
              <button className="feed-action feed-skip" type="button" disabled={saving} onClick={() => void decide('skipped')}>
                <span className="feed-action-circle"><Icon name="close"/></span>
                <span>Пропустить</span>
              </button>
              <button className="feed-action feed-save" type="button" disabled={saving} onClick={() => void decide('saved')}>
                <span className="feed-action-circle"><Icon name="heart"/></span>
                <span>Сохранить</span>
              </button>
            </div>
            <p className="feed-swipe-hint">Свайп влево — пропустить · вправо — сохранить</p>
          </div>
          <aside className="feed-context" aria-label="Информация о подборе">
            <section>
              <p className="feed-context-label">ТЕКУЩИЙ ПОИСК</p>
              <h2>{activeProfile?.name || activeProfile?.position || 'Вакансии'}</h2>
              <p>{cards.length} в текущей подборке</p>
            </section>
            <section>
              <h2>Что совпало</h2>
              {matchedLabels.length ? (
                <ul className="feed-matches">
                  {matchedLabels.map((label) => <li key={label}><span aria-hidden="true">✓</span>{label}</li>)}
                </ul>
              ) : <p>Совпадения по заданным критериям не найдены в доступных данных.</p>}
              <p className="feed-context-note">Оценка учитывает твой порядок приоритетов. Это не вероятность трудоустройства.</p>
            </section>
            <section>
              <h2>За этот просмотр</h2>
              <div className="feed-session">
                <div><strong>{reviewed}</strong><span>Просмотрено</span></div>
                <div><strong>{savedCount}</strong><span>Сохранено</span></div>
              </div>
              <Link to="/profile" className="feed-context-link">Изменить поисковый профиль ↗</Link>
            </section>
          </aside>
          </div>
        ) : (
          <div className="feed-empty">
            <h2>{!profiles.length ? 'Нет активных поисков' : error ? 'Не удалось загрузить ленту' : 'Карточки закончились'}</h2>
            <p>{!profiles.length ? 'Создай активный поисковый запрос в профиле.' : 'Можно изменить условия поиска.'}</p>
            {!profiles.length ? <Link to="/profile">Перейти в профиль</Link> : hasMore ? (
              <button type="button" onClick={() => setPage((current) => current + 1)}>Следующие вакансии</button>
            ) : preview ? (
              <button type="button" onClick={() => { previewSeen.current = []; setFilters((current) => ({ ...current, min: '', max: '', version: current.version + 1 })); setSalaryMin(''); setSalaryMax('') }}>Начать заново</button>
            ) : null}
          </div>
        )}
        {preview && <p className="feed-preview-note">Предпросмотр · демонстрационные вакансии, действия не сохраняются в базе.</p>}
      </main>
      {notice && <div className="feed-notice" role="status"><span>{notice}</span><button type="button" onClick={() => setNotice('')} aria-label="Закрыть">×</button></div>}
    </div>
  )
}
