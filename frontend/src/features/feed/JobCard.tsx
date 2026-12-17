import { platforms } from '../../shared/format'
import { request } from '../../api/client'
import { useData } from '../../shared/useData'
import { useEffect, useRef, useState, type PointerEvent } from 'react'
import {
  MapPin,
  BriefcaseBusiness,
  Clock,
  TrainFront,
  Laptop,
  Check,
  Heart,
  X,
  ChevronRight,
} from 'lucide-react'
import type { Card, Decision } from '../../api/types'
import { criteria, experience, salary } from '../../shared/format'
import { Avatar, SourceLink, Modal } from '../../components/UI'

const periods: Record<string, string> = {
  MONTH: 'в месяц',
  YEAR: 'в год',
  HOUR: 'в час',
  SHIFT: 'за смену',
  DAY: 'в день',
  WEEK: 'в неделю',
  PROJECT: 'за проект',
  FLY_IN_FLY_OUT: 'за вахту',
  PER_SERVICE: 'за услугу',
}

export function Matches({ card }: { card: Card }) {
  return (
    <div className="matches">
      <h3>Что совпало</h3>
      {card.matched_criteria.length ? (
        <div className="chips">
          {card.matched_criteria.map((key) => (
            <span className="tag" key={key}>
              <Check />
              {criteria[key] || key}
            </span>
          ))}
        </div>
      ) : (
        <p>По указанным условиям совпадений пока нет.</p>
      )}
      <small>
        {card.match_score === null
          ? 'Для оценки нужны дополнительные предпочтения.'
          : 'Процент отражает совпадение с твоими приоритетами, включая частичные совпадения.'}
      </small>
    </div>
  )
}

function JobFacts({ card, full = false }: { card: Card; full?: boolean }) {
  const stationNames = [...new Set(card.metro_stations.map((s) => s.station_name).filter(Boolean))]
  const employer = card.employer_name || 'Компания не указана'
  const payNote = [
    card.salary_mode && (periods[card.salary_mode] || card.salary_mode),
    card.salary_gross === true ? 'до вычета налогов' : card.salary_gross === false ? 'на руки' : '',
  ]
    .filter(Boolean)
    .join(' · ')
  const score = card.match_score

  const skills = full ? card.key_skills : card.key_skills.slice(0, 4)
  return (
    <>
      <header className="job-head">
        <div className="employer">
          <Avatar name={employer} />
          <div>
            <b>{employer}</b>
            {(card.area_name || card.source) && (
              <small>
                <MapPin />
                <span>
                  {[card.area_name, card.source && platforms[card.source]]
                    .filter(Boolean)
                    .join(' · ')}
                </span>
              </small>
            )}
          </div>
        </div>
        <div
          className="score"
          aria-label={score === null ? 'Оценка недоступна' : 'Совпадение ' + score + '%'}
        >
          <strong
            style={{
              background: `conic-gradient(var(--orange) ${Math.max(0, Math.min(100, score ?? 0))}%, #f0eeea 0)`,
            }}
          >
            <span>{score === null ? '—' : score + '%'}</span>
          </strong>
          <small>Совпадение</small>
        </div>
      </header>
      <h2 className="job-title">{card.name}</h2>
      <div className="pay">
        <b>{salary(card)}</b>
        {(card.salary_from != null || card.salary_to != null) && payNote && (
          <small>{payNote}</small>
        )}
      </div>
      <div className="job-meta">
        {card.experience && (
          <span>
            <BriefcaseBusiness />
            <span>{experience[card.experience] || card.experience}</span>
          </span>
        )}
        {!!card.work_formats.length && (
          <span>
            <Laptop />
            <span>{card.work_formats.map((f) => f.name).join(', ')}</span>
          </span>
        )}
        {!!stationNames.length && (
          <span>
            <TrainFront />
            <span>{stationNames.join(', ')}</span>
          </span>
        )}
        {(card.schedule || card.employment) && (
          <span>
            <Clock />
            <span>{[card.schedule, card.employment].filter(Boolean).join(' · ')}</span>
          </span>
        )}
      </div>

      {skills.length > 0 && (
        <div className="chips job-skills">
          {skills.map((skill, i) => (
            <span className="tag" key={i}>
              {skill}
            </span>
          ))}
          {!full && card.key_skills.length > skills.length && (
            <strong>+{card.key_skills.length - skills.length}</strong>
          )}
        </div>
      )}
    </>
  )
}

function JobText({ card, full = false }: { card: Card; full?: boolean }) {
  if (card.source === 'habr' || card.source === 'geekjob') {
    const tags = card.requirements || card.description
    return (
      <div className="job-info">
        {tags && <section><h3>Навыки</h3><p>{tags}</p></section>}
        <p>Полное описание на сайте {platforms[card.source]}. Нажми «К источнику».</p>
      </div>
    )
  }
  const body = card.description || card.responsibilities
  const requirements = card.requirements !== body ? card.requirements : ''
  const separate =
    full &&
    card.description &&
    card.responsibilities &&
    !card.description.includes(card.responsibilities) &&
    card.responsibilities !== requirements
  return (
    <div className="job-info">
      {body && (
        <section>
          <h3>О вакансии</h3>
          <p>{body}</p>
        </section>
      )}
      {separate && (
        <section>
          <h3>Обязанности</h3>
          <p>{card.responsibilities}</p>
        </section>
      )}
      {requirements && (
        <section>
          <h3>Требования</h3>
          <p>{requirements}</p>
        </section>
      )}
      {!body && !requirements && (
        <section>
          <p>Описание доступно на сайте с вакансией.</p>
        </section>
      )}
    </div>
  )
}

function observe(card: Card, event: string) {
  if (card.ticket)
    void request('/vacancies/observe', {
      method: 'POST',
      body: { event, ticket: card.ticket, position: card.position },
    }).catch(() => {})
}

function Details({ card, preview }: { card: Card; preview: boolean }) {
  const { data, error, loading, reload } = useData<{
    description: string
    skills: string[]
    archived: boolean
  }>(preview || card.source === 'habr' || card.source === 'geekjob' ? null : '/vacancies/' + card.id + '/details')
  return (
    <>
      <JobFacts card={data?.skills.length ? { ...card, key_skills: data.skills } : card} full />
      {data?.archived && <strong>Вакансия в архиве</strong>}
      {card.address && card.address !== (card.area_name || card.source) && (
        <p style={{ overflowWrap: 'anywhere' }}>{card.address}</p>
      )}
      {card.skill_info && (
        <section style={{ overflowWrap: 'anywhere' }}>
          {!!card.skill_info.matched.length && (
            <p>
              <b>В твоём профиле и вакансии</b> · {card.skill_info.matched.join(', ')}
            </p>
          )}
          {!!card.skill_info.missing.length && (
            <p>
              <b>В требованиях, но не в профиле</b> · {card.skill_info.missing.join(', ')}
            </p>
          )}
          {!!card.skill_info.optional.length && (
            <p>
              <b>Будет плюсом</b> · {card.skill_info.optional.join(', ')}
            </p>
          )}
        </section>
      )}
      {card.source === 'habr' || card.source === 'geekjob' ? (
        <JobText card={card} full />
      ) : loading ? (
        <p role="status">Загружаем полное описание…</p>
      ) : data?.description ? (
        <section style={{ whiteSpace: 'pre-wrap', overflowWrap: 'anywhere', lineHeight: 1.55 }}>
          <h3>Полное описание</h3>
          {data.description}
        </section>
      ) : (
        <>
          {!preview && (
            <p>
              {error || 'Источник не передал полное описание.'} Ниже показан фрагмент.{' '}
              {error && (
                <button type="button" className="text-link" onClick={reload}>
                  Повторить
                </button>
              )}
            </p>
          )}
          <JobText card={card} full />
        </>
      )}
      <Matches card={card} />
    </>
  )
}
type Props = { preview: boolean; card: Card; decide: (choice: Decision) => void; saving: boolean }
export default function JobCard({ card, decide, saving, preview }: Props) {
  const start = useRef<{ x: number; y: number; id: number } | null>(null)
  const [delta, setDelta] = useState(0)
  const root = useRef<HTMLElement>(null)
  useEffect(() => {
    if (!card.ticket || !root.current) return
    let visible = false
    const report = () => {
      if (visible && document.visibilityState === 'visible') observe(card, 'shown')
    }
    const observer = new IntersectionObserver(
      ([entry]) => {
        visible = entry.intersectionRatio >= 0.5
        report()
      },
      { threshold: 0.5 },
    )
    observer.observe(root.current)
    document.addEventListener('visibilitychange', report)
    return () => {
      observer.disconnect()
      document.removeEventListener('visibilitychange', report)
    }
  }, [card])
  const [expanded, setExpanded] = useState(false)
  function down(e: PointerEvent<HTMLElement>) {
    if (
      saving ||
      !e.isPrimary ||
      e.button !== 0 ||
      (e.target as Element).closest('a,button,summary,details')
    )
      return
    start.current = { x: e.clientX, y: e.clientY, id: e.pointerId }
    e.currentTarget.setPointerCapture(e.pointerId)
  }
  function cancel() {
    start.current = null
    setDelta(0)
  }
  function move(e: PointerEvent<HTMLElement>, end = false) {
    if (start.current?.id !== e.pointerId) return
    const dx = e.clientX - start.current.x,
      dy = e.clientY - start.current.y
    if (Math.abs(dy) > Math.abs(dx) && Math.abs(dy) > 12) {
      cancel()
      return
    }
    if (end) {
      cancel()
      if (
        Math.abs(dx) >= Math.min(96, e.currentTarget.clientWidth * 0.25) &&
        Math.abs(dx) > Math.abs(dy) * 1.4
      )
        decide(dx > 0 ? 'saved' : 'skipped')
    } else if (Math.abs(dx) > 6 || delta) setDelta(Math.max(-120, Math.min(dx, 120)))
  }
  return (
    <>
      <article
        ref={root}
        className={'panel job' + (delta ? ' dragging' : '')}
        aria-label={card.name}
        onPointerDown={down}
        onPointerMove={(e) => move(e)}
        onPointerUp={(e) => move(e, true)}
        onPointerCancel={cancel}
        onLostPointerCapture={cancel}
        style={{ transform: delta ? `translateX(${delta}px) rotate(${delta / 36}deg)` : undefined }}
      >
        {Math.abs(delta) > 35 && (
          <div className={'drag-label ' + (delta > 0 ? 'like' : 'pass')}>
            {delta > 0 ? <Heart fill="currentColor" /> : <X />}
          </div>
        )}

        <JobFacts card={card} />
        <JobText card={card} />
        <div className="job-links">
          <button
            type="button"
            className="text-link"
            aria-haspopup="dialog"
            disabled={saving}
            onClick={() => {
              observe(card, 'details')
              setExpanded(true)
            }}
          >
            Подробнее <ChevronRight />
          </button>
          <span
            style={{ display: 'contents' }}
            onClickCapture={() => observe(card, 'source_click')}
          >
            <SourceLink url={card.url} />
          </span>
        </div>
      </article>
      {expanded && (
        <Modal wide title="Вакансия" onClose={() => setExpanded(false)}>
          <div className="job-detail modal-content">
            <Details card={card} preview={preview} />
          </div>
          <div className="modal-foot job-links">
            <button className="btn dark" type="button" onClick={() => setExpanded(false)}>
              К карточке
            </button>
            <span
              style={{ display: 'contents' }}
              onClickCapture={() => observe(card, 'source_click')}
            >
              <SourceLink url={card.url} />
            </span>
          </div>
        </Modal>
      )}
    </>
  )
}
