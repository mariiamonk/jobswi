import { useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, Trash2 } from 'lucide-react'
import type { Favorite, Status } from '../api/types'
import { messageOf, request } from '../api/client'
import { useNotice, useWorkspace } from '../shared/hooks'
import { useData } from '../shared/useData'
import { date, salary, statuses, experience } from '../shared/format'
import { Avatar, Confirm, Empty, Loading, Problem, SearchBox, SourceLink } from '../components/UI'
import { demoFavorites, updateDemo } from '../features/feed/demo'

const summaries = [
  ['all', 'Всего'],
  ['applied', 'Отклик отправлен'],
  ['waiting', 'Жду ответа'],
  ['interview', 'Собеседования'],
] as const
const options = Object.entries(statuses).map(([id, title]) => (
  <option key={id} value={id}>
    {title}
  </option>
))
export default function FavoritesPage() {
  const { preview } = useWorkspace()
  const { data, error, loading, reload } = useData<{ items: Favorite[] }>(
    preview ? null : '/vacancies/favorites',
  )
  if (error) return <Problem text={error} retry={reload} />
  if (loading) return <Loading>Загружаем избранное…</Loading>
  return <Favorites initial={data?.items} preview={preview} />
}

function Favorites({ initial, preview }: { initial?: Favorite[]; preview: boolean }) {
  const [jobs, setJobs] = useState(() => (preview ? demoFavorites() : (initial ?? [])))
  const [query, setQuery] = useState('')
  const [filter, setFilter] = useState<Status | 'all'>('all')
  const [pending, setPending] = useState(false)
  const [remove, setRemove] = useState<Favorite>()
  const notify = useNotice()
  const feed = preview ? '/search?preview=1' : '/search'
  const filtered = jobs.filter(
    (job) =>
      (filter === 'all' || filter === job.status) &&
      (job.name + ' ' + (job.employer_name || ''))
        .toLowerCase()
        .includes(query.trim().toLowerCase()),
  )
  async function change(id: number, status: Status) {
    if (pending) return
    setPending(true)
    try {
      if (preview) updateDemo(id, status)
      else await request('/vacancies/favorites/' + id, { method: 'PATCH', body: { status } })
      setJobs((list) => list.map((job) => (job.id === id ? { ...job, status } : job)))
      notify('Статус изменён')
    } catch (err) {
      notify(messageOf(err), true)
    } finally {
      setPending(false)
    }
  }
  async function discard() {
    if (!remove) return
    if (preview) updateDemo(remove.id, 'skipped')
    else await request('/vacancies/favorites/' + remove.id, { method: 'DELETE' })
    setJobs((list) => list.filter((job) => job.id !== remove.id))
    notify('Вакансия удалена из избранного')
  }
  return (
    <>
      <div className="page-head">
        <div>
          <h1>Избранное</h1>
          {!!jobs.length && (
            <p>
              {preview
                ? 'Попробуй изменить статус. Демо не отправляет отклики.'
                : 'Отправляй отклик на сайте с вакансией и отмечай его статус здесь.'}
            </p>
          )}
        </div>
        {!!jobs.length && (
          <Link className="btn dark desktop-action" to={feed}>
            К вакансиям <ArrowRight />
          </Link>
        )}
      </div>
      {!jobs.length ? (
        <Empty title="Здесь будут твои вакансии">
          <p>Сохрани интересное предложение в ленте, чтобы вернуться к нему позже.</p>
          <Link to={feed} className="btn primary">
            К вакансиям <ArrowRight />
          </Link>
        </Empty>
      ) : (
        <>
          <div className="metrics" role="group" aria-label="Быстрые фильтры">
            {summaries.map(([key, title], i) => (
              <button
                type="button"
                className={'metric tint-' + [1, 2, 0, 3][i]}
                key={key}
                aria-pressed={filter === key}
                onClick={() => setFilter(filter === key ? 'all' : key)}
              >
                <span>{title}</span>
                <b>
                  {key === 'all' ? jobs.length : jobs.filter((job) => job.status === key).length}
                </b>
              </button>
            ))}
          </div>
          <div className="list-tools">
            <SearchBox label="Вакансия или компания" value={query} onChange={setQuery} />
            <select
              aria-label="Фильтр по статусу"
              value={filter}
              onChange={(e) => setFilter(e.target.value as Status | 'all')}
            >
              <option value="all">Все статусы</option>
              {options}
            </select>
            <span aria-live="polite">Найдено: {filtered.length}</span>
          </div>
          <div className="stack favorite-list">
            {filtered.map((job) => (
              <article className="panel favorite" key={job.id}>
                <div className="favorite-main">
                  <Avatar name={job.employer_name || job.name} />
                  <div className="favorite-summary">
                    <small>
                      {[job.employer_name, job.area_name].filter(Boolean).join(' · ') ||
                        'Компания не указана'}
                    </small>
                    <h2>{job.name}</h2>
                  </div>
                  <div className="favorite-more">
                    <strong>{salary(job)}</strong>
                    <p>
                      {[
                        job.experience && (experience[job.experience] || job.experience),
                        'Сохранено ' + date(job.saved_at),
                      ]
                        .filter(Boolean)
                        .join(' · ')}
                    </p>
                    {job.is_open === false && <span className="badge red">Вакансия закрыта</span>}
                  </div>
                </div>
                <div className="favorite-tools">
                  <label>
                    Статус отклика
                    <select
                      aria-label={'Статус отклика · ' + job.name}
                      className={'status ' + job.status}
                      value={job.status}
                      disabled={pending}
                      onChange={(e) => change(job.id, e.target.value as Status)}
                    >
                      {options}
                    </select>
                  </label>
                  <div className="between">
                    <SourceLink url={job.url} />
                    <button
                      type="button"
                      className="icon-btn danger-text"
                      disabled={pending}
                      title="Убрать из избранного"
                      aria-label={'Удалить из избранного ' + job.name}
                      onClick={() => setRemove(job)}
                    >
                      <Trash2 />
                    </button>
                  </div>
                </div>
              </article>
            ))}
            {!filtered.length && (
              <Empty title="Ничего не найдено">
                <p>Попробуй изменить запрос или выбрать другой статус.</p>
                <button
                  className="btn dark"
                  onClick={() => {
                    setFilter('all')
                    setQuery('')
                  }}
                >
                  Сбросить фильтры
                </button>
              </Empty>
            )}
          </div>
        </>
      )}
      {remove && (
        <Confirm
          title="Убрать из избранного?"
          onClose={() => setRemove(undefined)}
          action={discard}
        >
          <p>
            Вакансия «{remove.name}» исчезнет из списка и останется отмеченной как просмотренная.
          </p>
        </Confirm>
      )}
    </>
  )
}
