import { Sessions } from "../components/Operations"
import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowRight,
  Plus,
  Check,
  Pause,
  Play,
  Pencil,
  Trash2,
  MapPin,
  BadgeCheck,
} from 'lucide-react'
import { ApiError, request, messageOf } from '../api/client'
import type { Preference, Profile } from '../api/types'
import { useWorkspace, useNotice } from '../shared/hooks'
import { experience, formats } from '../shared/format'
import { useData } from '../shared/useData'
import { Loading, Problem, Avatar, Empty, Confirm, ErrorLine } from '../components/UI'
import PreferenceEditor from '../features/profile/PreferenceEditor'

function Account() {
  const { user, rename } = useWorkspace()
  const notify = useNotice()
  const [name, setName] = useState(user?.name ?? '')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function save(event: FormEvent) {
    event.preventDefault()
    if (!name.trim() || busy) return
    setBusy(true)
    setError('')
    try {
      const path = '/profiles/me'
      const body = { name: name.trim() }
      const result = await request<Profile>(path, { method: 'PATCH', body }).catch((err) => {
        if (err instanceof ApiError && err.status === 404)
          return request<Profile>(path, { method: 'POST', body })
        throw err
      })
      rename(result.name)
      setName(result.name ?? '')
      notify('Имя сохранено')
    } catch (err) {
      setError(messageOf(err))
    } finally {
      setBusy(false)
    }
  }
  if (!user) return null
  return (
    <aside className="account panel">
      <div className="identity">
        <Avatar name={user.name || user.email} />
        <div>
          <h2>{user.name || 'Мой аккаунт'}</h2>
          <p>{user.email}</p>
        </div>
      </div>
      <span className={'badge ' + (user.is_email_verified ? 'green' : 'orange')}>
        {user.is_email_verified ? (
          <>
            <BadgeCheck />
            Почта подтверждена
          </>
        ) : (
          'Почта не подтверждена'
        )}
      </span>
      <form onSubmit={save} className="stack">
        <label>
          Имя
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            autoComplete="name"
            required
            maxLength={100}
            disabled={busy}
          />
        </label>
        <ErrorLine text={error} />
        <button
          className="btn outline"
          disabled={busy || !name.trim() || name.trim() === user.name}
        >
          <Check />
          {busy ? 'Сохраняем…' : 'Сохранить имя'}
        </button>
      </form>
    </aside>
  )
}

export default function ProfilePage() {
  const { data, error, loading, reload } = useData<Preference[]>('/search-preferences')
  const notify = useNotice()
  const [edit, setEdit] = useState<Preference | 'new'>()
  const [remove, setRemove] = useState<Preference>()
  const [pending, setPending] = useState(false)
  async function toggle(item: Preference) {
    setPending(true)
    try {
      await request('/search-preferences/' + item.id, {
        method: 'PATCH',
        body: { is_active: !item.is_active },
      })
      notify(item.is_active ? 'Поиск приостановлен. Настройки сохранены.' : 'Поиск снова активен')
      reload()
    } catch (err) {
      notify(messageOf(err), true)
    } finally {
      setPending(false)
    }
  }
  const create = (
    <button className="btn primary" onClick={() => setEdit('new')}>
      <Plus />
      Новый поиск
    </button>
  )
  return (
    <>
      <div className="page-head">
        <h1>Мой профиль</h1>
        {!!data?.length && create}
      </div>
      <Sessions />
      <div className="profile-layout">
        <Account />
        <section className="saved-searches">
          <h2>Мои поиски {data && <span>{data.length}</span>}</h2>
          {loading ? (
            <Loading />
          ) : error ? (
            <Problem text={error} retry={reload} />
          ) : !data?.length ? (
            <Empty title="Какую работу ты ищешь?">
              <p>
                Укажи должность и условия. Для разных направлений можно создать отдельные поиски.
              </p>
              {create}
            </Empty>
          ) : (
            data.map((item) => (
              <article className="panel preference" key={item.id}>
                <div className="between">
                  <h3>{item.name || item.position}</h3>
                  <span className={'badge ' + (item.is_active ? 'green' : '')}>
                    {item.is_active ? 'Активен' : 'На паузе'}
                  </span>
                </div>
                {(item.name || item.positions.length > 1) && (
                  <p>{[...new Set([item.position, ...item.positions])].join(', ')}</p>
                )}
                <p className="location">
                  <MapPin />
                  {[
                    item.city_name || 'Любой город',
                    item.experience && (experience[item.experience] || item.experience),
                    item.work_format && (formats[item.work_format] || item.work_format),
                  ]
                    .filter(Boolean)
                    .join(' · ')}
                </p>
                {item.metro_stations.length > 0 && (
                  <p>Метро · {[...new Set(item.metro_stations.map((s) => s.name))].join(', ')}</p>
                )}
                {item.skills.length > 0 && (
                  <div className="chips">
                    {item.skills.map((skill) => (
                      <span className="tag" key={skill}>
                        {skill}
                      </span>
                    ))}
                  </div>
                )}
                <div className="preference-actions">
                  {item.is_active && (
                    <Link className="text-link" to={'/search?profile=' + item.id}>
                      К вакансиям <ArrowRight />
                    </Link>
                  )}
                  <button
                    type="button"
                    className="text-link"
                    disabled={pending}
                    onClick={() => setEdit(item)}
                  >
                    <Pencil />
                    Изменить
                  </button>
                  <button
                    type="button"
                    className="icon-btn"
                    title={
                      item.is_active
                        ? 'Скрыть поиск из ленты, сохранив настройки'
                        : 'Вернуть поиск в ленту'
                    }
                    aria-label={item.is_active ? 'Приостановить поиск' : 'Возобновить поиск'}
                    disabled={pending}
                    onClick={() => toggle(item)}
                  >
                    {item.is_active ? <Pause /> : <Play />}
                  </button>
                  <button
                    type="button"
                    className="icon-btn danger-text"
                    title="Удалить поиск"
                    aria-label="Удалить поиск"
                    disabled={pending}
                    onClick={() => setRemove(item)}
                  >
                    <Trash2 />
                  </button>
                </div>
              </article>
            ))
          )}
        </section>
      </div>
      {edit && (
        <PreferenceEditor
          item={edit === 'new' ? undefined : edit}
          onClose={() => setEdit(undefined)}
          onSaved={() => {
            notify(edit === 'new' ? 'Поиск создан' : 'Изменения сохранены')
            setEdit(undefined)
            reload()
          }}
        />
      )}
      {remove && (
        <Confirm
          title="Удалить поиск?"
          onClose={() => setRemove(undefined)}
          action={async () => {
            await request('/search-preferences/' + remove.id, { method: 'DELETE' })
            notify('Поиск удалён')
            reload()
          }}
        >
          <p>
            Поиск «{remove.name || remove.position}» будет удалён. Отменить это действие нельзя.
          </p>
        </Confirm>
      )}
    </>
  )
}
