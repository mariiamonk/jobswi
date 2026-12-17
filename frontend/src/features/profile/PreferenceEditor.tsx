import { useState, type FormEvent } from 'react'
import { ArrowUp, ArrowDown, GripVertical, Check } from 'lucide-react'
import { request, messageOf } from '../../api/client'
import type { Preference } from '../../api/types'
import { experience, formats, criteria } from '../../shared/format'
import { ErrorLine, Modal } from '../../components/UI'
import { CitySelect, MetroSelect } from './Location'

const schedules = {
  fullDay: 'Полный день',
  shift: 'Сменный график',
  flexible: 'Гибкий график',
  flyInFlyOut: 'Вахта',
}
const employment = {
  full: 'Полная занятость',
  part: 'Частичная занятость',
  project: 'Проектная работа',
  probation: 'Стажировка',
  volunteer: 'Волонтёрство',
}
const split = (value: string) => [
  ...new Set(
    value
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean),
  ),
]

function Options({
  label,
  title,
  choices,
  values,
}: {
  label: string
  title: string
  choices: Record<string, string>
  values: string[]
}) {
  return (
    <fieldset>
      <legend>{title}</legend>
      <div className="chips">
        {Object.entries(choices).map(([id, text]) => (
          <label className="check-chip" key={id}>
            <input type="checkbox" name={label} value={id} defaultChecked={values.includes(id)} />
            {text}
          </label>
        ))}
      </div>
    </fieldset>
  )
}

function Priorities({ order, setOrder }: { order: string[]; setOrder: (items: string[]) => void }) {
  const [drag, setDrag] = useState<number | null>(null)
  function move(from: number, to: number) {
    if (to < 0 || to >= order.length) return
    const copy = order.slice()
    copy.splice(to, 0, copy.splice(from, 1)[0])
    setOrder(copy)
  }
  return (
    <section className="priorities">
      <h3>Приоритеты</h3>
      <p>
        Подними самое важное стрелками или перетащи строку. Если выберешь «Без опыта», в ленту
        попадут только вакансии без требований к стажу. Для остальных уровней возможны соседние
        категории.
      </p>
      <ol>
        {order.map((key, i) => (
          <li
            key={key}
            draggable
            onDragStart={(e) => {
              setDrag(i)
              e.dataTransfer.setData('text/plain', key)
            }}
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              e.preventDefault()
              if (drag !== null) move(drag, i)
              setDrag(null)
            }}
            onDragEnd={() => setDrag(null)}
          >
            <GripVertical />
            <span>{i + 1}</span>
            <b>{criteria[key]}</b>
            <button
              className="icon-btn"
              type="button"
              aria-label={'Поднять ' + criteria[key]}
              disabled={i === 0}
              onClick={() => move(i, i - 1)}
            >
              <ArrowUp />
            </button>
            <button
              className="icon-btn"
              type="button"
              aria-label={'Опустить ' + criteria[key]}
              disabled={i === order.length - 1}
              onClick={() => move(i, i + 1)}
            >
              <ArrowDown />
            </button>
          </li>
        ))}
      </ol>
    </section>
  )
}

type Props = { item?: Preference; onClose: () => void; onSaved: () => void }

export default function PreferenceEditor({ item, onClose, onSaved }: Props) {
  const [city, setCity] = useState({ id: item?.city_id ?? '', name: item?.city_name ?? '' })
  const [metro, setMetro] = useState(item?.metro_stations ?? [])
  const [order, setOrder] = useState(() => [
    ...new Set([
      ...(item?.priority_order ?? []).filter((key) => Object.hasOwn(criteria, key)),
      ...Object.keys(criteria),
    ]),
  ])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy) return
    const form = new FormData(event.currentTarget)
    const field = (key: string) => String(form.get(key) ?? '').trim()
    const position = field('position')
    if (!position) {
      document.getElementById('position')?.focus()
      return setError('Укажи должность.')
    }
    if (city.name.trim() && !city.id) {
      document.getElementById('city')?.focus()
      return setError('Выбери город из списка.')
    }
    const body = {
      name: field('name') || null,
      position,
      focus: field('focus').trim() || null,
      positions: [...new Set([position, ...split(field('positions'))])],
      skills: split(field('skills')),
      city_id: city.id || null,
      city_name: city.name.trim() || null,
      metro_stations: metro,
      experience: field('experience') || null,
      work_format: field('format') || null,
      schedules: form.getAll('schedules'),
      employment_types: form.getAll('employment'),
      priority_order: order,
      ...(item ? { is_active: form.has('active') } : {}),
    }
    setBusy(true)
    setError('')
    try {
      await request('/search-preferences' + (item ? '/' + item.id : ''), {
        method: item ? 'PATCH' : 'POST',
        body,
      })
      onSaved()
    } catch (err) {
      setError(messageOf(err))
      setBusy(false)
    }
  }
  return (
    <Modal title={item ? 'Изменить поиск' : 'Новый поиск'} onClose={onClose} wide busy={busy}>
      <form className="editor" onSubmit={submit}>
        <fieldset disabled={busy} className="modal-content">
          <label>
            Должность *
            <input
              name="position"
              id="position"
              required
              maxLength={150}
              defaultValue={item?.position}
              placeholder="Например, аналитик данных"
            />
          </label>
          <label>
            Другие названия должности
            <input
              name="positions"
              defaultValue={item?.positions.filter((p) => p !== item.position).join(', ')}
              placeholder="Data Analyst, продуктовый аналитик"
            />
            <small>Раздели названия запятыми.</small>
          </label>
          <label>
            Чем хочу заниматься
            <textarea
              name="focus"
              defaultValue={item?.focus ?? ''}
              rows={3}
              maxLength={400}
              style={{
                font: 'inherit',
                padding: '12px',
                border: '1px solid #ccc',
                borderRadius: 14,
                width: '100%',
                resize: 'vertical',
              }}
              placeholder="Например, консультировать покупателей, подбирать товары и работать на кассе"
            />
            <small>
              Необязательно. Опиши задачи и сферу, особенно если должность звучит широко. Личные
              данные не нужны.
            </small>
          </label>
          <label>
            Название поиска
            <input
              name="name"
              maxLength={100}
              defaultValue={item?.name ?? ''}
              placeholder="Например, стажировка в IT"
            />
            <small>Если оставить пустым, используем должность.</small>
          </label>
          <label>
            Навыки через запятую
            <input
              name="skills"
              defaultValue={item?.skills.join(', ')}
              placeholder="SQL, Python, Excel"
            />
          </label>
          <CitySelect
            city={city}
            choose={(value) => {
              if (value.id !== city.id) setMetro([])
              setCity(value)
            }}
          />
          <MetroSelect key={city.id} cityId={city.id} value={metro} onChange={setMetro} />
          <div className="form-grid">
            <label>
              Опыт работы
              <select name="experience" defaultValue={item?.experience ?? ''}>
                <option value="">Любой</option>
                {Object.entries(experience).map(([id, label]) => (
                  <option key={id} value={id}>
                    {label}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Формат работы
              <select name="format" defaultValue={item?.work_format ?? ''}>
                <option value="">Любой</option>
                {Object.entries(formats).map(([id, label]) => (
                  <option key={id} value={id}>
                    {label}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <Options
            label="schedules"
            title="График работы"
            choices={schedules}
            values={item?.schedules ?? []}
          />
          <Options
            label="employment"
            title="Тип занятости"
            choices={employment}
            values={item?.employment_types ?? []}
          />
          <small>Зарплату можно настроить в ленте вакансий.</small>
          <Priorities order={order} setOrder={setOrder} />
          {item && (
            <label className="active-toggle">
              <input type="checkbox" name="active" defaultChecked={item.is_active} />
              Показывать этот поиск в ленте
            </label>
          )}
        </fieldset>
        <div className="modal-foot">
          <ErrorLine text={error} />
          <button type="button" className="btn outline" disabled={busy} onClick={onClose}>
            Отмена
          </button>
          <button type="submit" className="btn primary" disabled={busy}>
            <Check />
            {busy ? 'Сохраняем…' : item ? 'Сохранить' : 'Создать поиск'}
          </button>
        </div>
      </form>
    </Modal>
  )
}
