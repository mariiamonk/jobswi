import { useState, type FormEvent } from 'react'
import { ArrowLeft, ArrowRight, RotateCw } from 'lucide-react'
import { request, messageOf } from '../api/client'
import { useData } from '../shared/useData'
import { useWorkspace, useNotice } from '../shared/hooks'
import { Problem, Loading, Confirm, SearchBox } from '../components/UI'
import { Users, Vacancies, Logs } from '../features/admin/Tables'
import type {
  Change,
  AdminUser,
  AdminJob,
  Audit,
  Page,
  Stats,
  Section,
} from '../features/admin/types'

const tabs: Record<Section, string> = {
  users: 'Пользователи',
  vacancies: 'Вакансии',
  'audit-logs': 'Журнал',
}
const states = {
  all: 'Все вакансии',
  open: 'Актуальные',
  closed: 'Закрытые',
  unknown: 'Не проверены',
  hidden: 'Скрытые',
}

function RankingStats() {
  const { data, error, reload } = useData<Record<string, number>>('/admin/ranking')
  if (error) return <Problem text={error} retry={reload} />
  if (!data) return <Loading>Загружаем статистику ленты…</Loading>
  const percent = (n: number) =>
    data.shown ? Math.round((1000 * n) / data.shown) / 10 + ' %' : '—'
  return (
    <details className="panel" style={{ padding: '1rem', marginBlock: '1rem' }}>
      <summary style={{ cursor: 'pointer', fontWeight: 700 }}>
        Лента за 7 дней · {data.shown} показов
      </summary>
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit,minmax(145px,1fr))',
          gap: '1rem',
          marginBlock: '1rem',
        }}
      >
        {Object.entries({
          users: 'Пользователи',
          details: 'Открыли описание',
          clicks: 'К источнику',
          saved: 'Сохранили',
          skipped: 'Пропустили',
        }).map(([k, label]) => (
          <div key={k}>
            {label}
            <br />
            <b>{data[k]}</b> {k !== 'users' && <small>· {percent(data[k])}</small>}
          </div>
        ))}
      </div>
      <small>
        Доли рассчитаны от показов. Одна карточка может участвовать в нескольких действиях.
      </small>
      <button type="button" className="text-link" onClick={reload}>
        Обновить показатели
      </button>
    </details>
  )
}

function Dashboard({ stats: s }: { stats: Stats }) {
  return (
    <section className="metrics admin-stats" aria-label="Статистика">
      <article className="metric tint-1">
        <span>Пользователи</span>
        <b>{s.total_users}</b>
        <small>
          Активных аккаунтов: {s.active_users}
          <br />
          Заблокировано: {s.blocked_users}
        </small>
      </article>
      <article className="metric tint-2">
        <span>Входили за 7 дней</span>
        <b>{s.users_logged_in_last_7_days}</b>
        <small>Регистраций за неделю: {s.registrations_last_7_days}</small>
      </article>
      <article className="metric tint-3">
        <span>Открытые вакансии</span>
        <b>{s.open_vacancies}</b>
        <small>
          Закрыто: {s.closed_vacancies}
          <br />
          Без проверки: {s.unknown_vacancies}
        </small>
      </article>
      <article className="metric tint-0">
        <span>Все вакансии</span>
        <b>{s.total_vacancies}</b>
        <small>
          Скрыто: {s.hidden_vacancies}
          <br />
          Поисков в профилях: {s.total_searches}
        </small>
      </article>
    </section>
  )
}

type Filter = { q: string; page: number; status: string }
const first: Filter = { q: '', page: 1, status: 'all' }

export default function AdminPage() {
  const { user } = useWorkspace()
  const notify = useNotice()
  const [tab, setTab] = useState<Section>('users')
  const [filters, setFilters] = useState<Record<Section, Filter>>({
    users: first,
    vacancies: first,
    'audit-logs': first,
  })
  const [query, setQuery] = useState('')
  const [confirmation, ask] = useState<Change>()
  const [pending, setPending] = useState<number | null>(null)
  const filter = filters[tab]
  const params = new URLSearchParams({ page: String(filter.page), per_page: '20' })
  if (filter.q) params.set('q', filter.q)
  if (tab === 'vacancies') params.set('status', filter.status)
  const dashboard = useData<Stats>('/admin/dashboard')
  const list = useData<Page<AdminUser> | Page<AdminJob> | Page<Audit>>(
    '/admin/' + tab + '?' + params,
  )
  const data = list.data
  const last = data ? Math.max(1, Math.ceil(data.total / data.per_page)) : 1
  function update(patch: Partial<Filter>) {
    setFilters((current) => ({ ...current, [tab]: { ...current[tab], ...patch } }))
  }
  function search(e: FormEvent) {
    e.preventDefault()
    update({ q: query.trim(), page: 1 })
  }
  function refresh() {
    dashboard.reload()
    list.reload()
  }
  async function apply(change: Change) {
    await request(change.path, { method: change.method, body: change.body })
    notify('Изменения сохранены')
    if (
      tab === 'vacancies' &&
      filter.status !== 'all' &&
      data?.items.length === 1 &&
      filter.page > 1
    )
      update({ page: filter.page - 1 })
    refresh()
  }
  async function check(id: number) {
    setPending(id)
    try {
      await request('/admin/vacancies/' + id + '/check', { method: 'POST' })
      notify('Актуальность вакансии проверена')
      refresh()
    } catch (err) {
      notify(messageOf(err), true)
    } finally {
      setPending(null)
    }
  }
  return (
    <>
      <div className="page-head">
        <h1>Управление</h1>
        <button
          className="btn outline compact"
          disabled={list.loading || dashboard.loading || pending !== null}
          onClick={refresh}
        >
          <RotateCw />
          Обновить
        </button>
      </div>
      {dashboard.error ? (
        <Problem text={dashboard.error} retry={dashboard.reload} />
      ) : dashboard.data ? (
        <Dashboard stats={dashboard.data} />
      ) : (
        <Loading>Загружаем статистику…</Loading>
      )}
      <RankingStats />
      <section className="panel control">
        <nav className="tabs" aria-label="Разделы управления">
          {(Object.keys(tabs) as Section[]).map((id) => (
            <button
              type="button"
              aria-pressed={tab === id}
              key={id}
              onClick={() => {
                setTab(id)
                setQuery(filters[id].q)
              }}
            >
              {tabs[id]}
            </button>
          ))}
        </nav>
        {tab !== 'audit-logs' && (
          <form className="list-tools" onSubmit={search}>
            <SearchBox
              value={query}
              onChange={setQuery}
              label={tab === 'users' ? 'Имя или почта' : 'Вакансия, компания, город или ID'}
              maxLength={tab === 'users' ? 120 : 160}
            />
            {tab === 'vacancies' && (
              <select
                value={filter.status}
                aria-label="Состояние вакансии"
                onChange={(e) => update({ q: query.trim(), page: 1, status: e.target.value })}
              >
                {Object.entries(states).map(([id, title]) => (
                  <option key={id} value={id}>
                    {title}
                  </option>
                ))}
              </select>
            )}
            <button className="btn dark" type="submit">
              Найти
            </button>
          </form>
        )}
        {tab === 'audit-logs' && <p className="log-caption">Журнал действий администраторов</p>}
        {list.error ? (
          <Problem text={list.error} retry={list.reload} />
        ) : !data ? (
          <Loading />
        ) : (
          <>
            {!data.items.length ? (
              <div className="loading">Нет записей</div>
            ) : tab === 'users' && user ? (
              <Users items={data.items as AdminUser[]} me={user} ask={ask} />
            ) : tab === 'vacancies' ? (
              <Vacancies
                items={data.items as AdminJob[]}
                pending={pending}
                check={check}
                ask={ask}
              />
            ) : (
              <Logs items={data.items as Audit[]} />
            )}
            <div className="pagination">
              <small>Всего: {data.total}</small>
              <div className="row">
                <button
                  type="button"
                  className="icon-btn outline"
                  aria-label="Предыдущая страница"
                  disabled={data.page <= 1}
                  onClick={() => update({ page: data.page - 1 })}
                >
                  <ArrowLeft />
                </button>
                <span>
                  {data.page} из {last}
                </span>
                <button
                  type="button"
                  className="icon-btn outline"
                  aria-label="Следующая страница"
                  disabled={data.page >= last}
                  onClick={() => update({ page: data.page + 1 })}
                >
                  <ArrowRight />
                </button>
              </div>
            </div>
          </>
        )}
      </section>
      {confirmation && (
        <Confirm
          title={confirmation.title}
          label={confirmation.label}
          danger={confirmation.danger}
          onClose={() => ask(undefined)}
          action={() => apply(confirmation)}
        >
          <p>{confirmation.target}</p>
        </Confirm>
      )}
    </>
  )
}
