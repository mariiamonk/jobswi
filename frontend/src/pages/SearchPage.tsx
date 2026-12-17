import { useEffect, useMemo, useState, useRef } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { ArrowRight, Heart, SlidersHorizontal, X, RotateCcw } from 'lucide-react'
import { useWorkspace } from '../shared/hooks'
import { useData } from '../shared/useData'
import { Empty, Modal, Problem } from '../components/UI'
import type { Preference, Decision } from '../api/types'
import { resetDemo } from '../features/feed/demo'
import { useFeed, type Filters } from '../features/feed/useFeed'
import FilterForm, { type ProfileChoice } from '../features/feed/FilterForm'
import JobCard, { Matches } from '../features/feed/JobCard'

function CatLoader() {
  const [slow, setSlow] = useState(false)
  useEffect(() => {
    const timer = window.setTimeout(() => setSlow(true), 7000)
    return () => window.clearTimeout(timer)
  }, [])
  return (
    <div className="panel cat-loader" role="status" aria-live="polite">
      <picture aria-hidden="true">
        <source media="(prefers-reduced-motion: reduce)" srcSet="/jobswi-run.png" />
        <img src="/jobswi-run.gif" alt="" width="480" height="255" />
      </picture>
      <h2>Подбираем вакансии…</h2>
      <p>
        {slow
          ? 'Поиск занимает чуть больше времени. Можно подождать здесь.'
          : 'Кот уже в пути за твоей подборкой.'}
      </p>
    </div>
  )
}

const examples = [{ id: 1, name: 'Аналитика данных', position: 'Аналитик' }]
export default function SearchPage() {
  const { preview } = useWorkspace()
  const { data, error, loading, reload } = useData<Preference[]>(
    preview ? null : '/search-preferences',
  )
  const [params, setParams] = useSearchParams()
  const [range, setRange] = useState<DeckProps['range']>({ min: '', max: '', radius: 1500 })
  const profiles = preview ? examples : (data?.filter((p) => p.is_active) ?? [])
  const selected = profiles.find((p) => String(p.id) === params.get('profile')) || profiles[0]
  if (loading) return <CatLoader />
  if (error) return <Problem text={error} retry={reload} />
  if (!selected)
    return (
      <Empty title="Нет активных поисков">
        <p>
          {data?.length
            ? 'Возобнови поиск в профиле или создай новый.'
            : 'В профиле укажи должность, чтобы увидеть подборку вакансий.'}
        </p>
        <Link className="btn primary" to="/profile">
          Перейти в профиль <ArrowRight />
        </Link>
      </Empty>
    )
  const initial = String(selected.id)
  // В адресе сохраняем только профиль. Зарплата остаётся в текущей ленте.
  function setFilters({ profile, min, max, radius, source }: Filters) {
    setRange({ min, max, radius, source })
    if (!preview && profile !== initial) setParams({ profile }, { replace: true })
  }
  return (
    <Deck
      key={initial}
      profiles={profiles}
      initial={initial}
      preview={preview}
      range={range}
      setFilters={setFilters}
    />
  )
}

type DeckProps = {
  profiles: ProfileChoice[]
  initial: string
  preview: boolean
  range: Pick<Filters, 'min' | 'max' | 'radius' | 'source'>
  setFilters: (filters: Filters) => void
}
function Deck({ profiles, initial, preview, range, setFilters }: DeckProps) {
  const filters = useMemo(() => ({ profile: initial, ...range }), [initial, range])
  const [mobile, setMobile] = useState(false)
  const [counts, setCounts] = useState({ total: 0, saved: 0 })
  const { batch, card, saving, decide, next } = useFeed(filters, preview)
  const active = profiles.find((p) => String(p.id) === filters.profile)
  const deck = useRef<HTMLDivElement>(null)
  const uid = JSON.stringify(filters)
  function scrollUp() {
    if (deck.current && deck.current.getBoundingClientRect().top < 0)
      deck.current.scrollIntoView({ block: 'start', behavior: 'instant' })
  }
  function apply(value: Filters) {
    setFilters(value)
    setMobile(false)
    next()
    scrollUp()
  }
  function restart() {
    resetDemo()
    setCounts({ total: 0, saved: 0 })
    apply({ profile: initial, min: '', max: '', radius: 1500 })
  }
  async function choose(decision: Decision) {
    if (await decide(decision)) {
      setCounts((prev) => ({
        total: prev.total + 1,
        saved: prev.saved + Number(decision === 'saved'),
      }))
      scrollUp()
    }
  }
  useEffect(() => {
    function key(e: KeyboardEvent) {
      if (
        !card ||
        mobile ||
        saving ||
        document.querySelector('dialog[open]') ||
        e.repeat ||
        e.altKey ||
        e.ctrlKey ||
        e.metaKey ||
        e.shiftKey
      )
        return
      const target = e.target as Element
      if (
        target.closest('input,select,button,textarea,summary,a,dialog,[contenteditable]') &&
        !target.closest('.decisions')
      )
        return
      if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
        e.preventDefault()
        void choose(e.key === 'ArrowRight' ? 'saved' : 'skipped')
      }
    }
    window.addEventListener('keydown', key)
    return () => window.removeEventListener('keydown', key)
  })
  const form = (
    <FilterForm
      preview={preview}
      profiles={profiles}
      current={filters}
      onApply={apply}
      busy={saving}
      key={uid}
    />
  )
  return (
    <>
      <div className="page-head feed-title">
        <h1>Вакансии</h1>
        <span className="session-count">
          Просмотрено <b>{counts.total}</b>
          <span />
          Сохранено <b>{counts.saved}</b>
        </span>
      </div>
      <button
        type="button"
        className="mobile-filter"
        onClick={() => setMobile(true)}
        disabled={saving}
      >
        <span>{active?.name || active?.position}</span>
        <b>
          <SlidersHorizontal />
          Фильтры{(filters.min || filters.max) && ' · 1'}
        </b>
      </button>
      {mobile && (
        <Modal title="Фильтры" onClose={() => setMobile(false)}>
          <div className="modal-content">{form}</div>
        </Modal>
      )}
      <div className="feed-grid">
        <div className="deck" ref={deck}>
          <span className="sr-only" aria-live="polite" aria-atomic="true">
            {card && [card.name, card.employer_name].filter(Boolean).join(', ')}
          </span>
          {!batch ? (
            <CatLoader />
          ) : batch.error ? (
            <Problem text={batch.error} retry={() => next(batch.next)} />
          ) : card ? (
            <>
              <div className="swipe-clip">
                <JobCard
                  preview={preview}
                  key={card.id}
                  card={card}
                  saving={saving}
                  decide={choose}
                />
              </div>
              <div className="decisions">
                <button
                  type="button"
                  className="btn outline"
                  disabled={saving}
                  onClick={() => choose('skipped')}
                >
                  <X />
                  Пропустить
                </button>
                <button
                  type="button"
                  className="btn primary"
                  disabled={saving}
                  onClick={() => choose('saved')}
                >
                  <Heart fill="currentColor" />
                  Сохранить
                </button>
              </div>
            </>
          ) : (
            <Empty
              title={
                batch.more
                  ? 'Пока нет подходящих карточек'
                  : preview
                    ? 'Демокарточки закончились'
                    : 'Новых вакансий пока нет'
              }
            >
              {batch.more ? (
                <>
                  <p>
                    Первые страницы просмотрены или не подошли по условиям. В поиске ещё есть
                    результаты.
                  </p>
                  <button className="btn dark" onClick={() => next(batch.next)}>
                    Искать дальше <ArrowRight />
                  </button>
                </>
              ) : (
                <>
                  <p>
                    {filters.min || filters.max
                      ? 'Попробуй убрать ограничения по зарплате.'
                      : preview
                        ? 'В избранном можно попробовать разные статусы откликов.'
                        : 'Измени условия в профиле или проверь обновления позже.'}
                  </p>
                  {(filters.min || filters.max) && (
                    <button
                      className="btn outline"
                      onClick={() => apply({ ...filters, min: '', max: '', radius: 1500 })}
                    >
                      Убрать ограничения
                    </button>
                  )}
                  {preview ? (
                    <button className="btn dark" onClick={restart}>
                      <RotateCcw />
                      Начать заново
                    </button>
                  ) : (
                    <Link className="btn dark" to="/profile">
                      Изменить поиск
                    </Link>
                  )}
                </>
              )}
              <Link className="text-link" to={preview ? '/favorites?preview=1' : '/favorites'}>
                К избранному <ArrowRight />
              </Link>
            </Empty>
          )}
        </div>
        <aside className="feed-side">
          <section className="panel">
            {form}
            {!preview && (
              <Link className="text-link" to="/profile">
                Изменить поиски <ArrowRight />
              </Link>
            )}
          </section>
          {card && (
            <section className="panel">
              <Matches card={card} />
            </section>
          )}
        </aside>
      </div>
    </>
  )
}
