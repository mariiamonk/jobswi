import { useState, type FormEvent } from 'react'
import type { Filters } from './useFeed'
import type { Preference } from '../../api/types'
import { ErrorLine } from '../../components/UI'

export type ProfileChoice = Pick<Preference, 'id' | 'name' | 'position'>
import { useData } from '../../shared/useData'
type Props = {
  preview?: boolean
  profiles: ProfileChoice[]
  current: Filters
  onApply: (filters: Filters) => void
  busy: boolean
}
export default function FilterForm({ preview, profiles, current, onApply, busy }: Props) {
  const { data: sources } = useData<Record<string, string>>(preview ? null : '/vacancies/sources')
  const [error, setError] = useState('')
  const [draft, setDraft] = useState(current)
  function submit(e: FormEvent) {
    e.preventDefault()
    if (draft.min && draft.max && Number(draft.min) > Number(draft.max))
      return setError('Сумма «от» больше суммы «до».')
    setError('')
    onApply({ ...draft })
  }
  return (
    <form className="filters stack" onSubmit={submit}>
      <label>
        Мой поиск
        <select
          value={draft.profile}
          disabled={busy}
          onChange={(e) => setDraft({ ...draft, profile: e.target.value })}
        >
          {profiles.map((item) => (
            <option value={item.id} key={item.id}>
              {item.name || item.position}
            </option>
          ))}
        </select>
      </label>
      {sources && Object.keys(sources).length > 1 && (
        <label>
          Источник
          <select
            value={draft.source || 'all'}
            disabled={busy}
            onChange={(e) => setDraft({ ...draft, source: e.target.value })}
          >
            <option value="all">Все площадки</option>
            {Object.entries(sources).map(([id, title]) => (
              <option key={id} value={id}>
                {title}
              </option>
            ))}
          </select>
        </label>
      )}
      <fieldset>
        <legend>Зарплата в месяц, ₽</legend>
        <div className="salary-range">
          <input
            aria-label="Зарплата от"
            type="number"
            min={0}
            step={1}
            max={2147483647}
            inputMode="numeric"
            placeholder="От"
            value={draft.min}
            disabled={busy}
            onChange={(e) => setDraft({ ...draft, min: e.target.value })}
          />
          <input
            aria-label="Зарплата до"
            type="number"
            min={0}
            step={1}
            max={2147483647}
            inputMode="numeric"
            placeholder="До"
            value={draft.max}
            disabled={busy}
            onChange={(e) => setDraft({ ...draft, max: e.target.value })}
          />
        </div>
        {(draft.min || draft.max) && (
          <small>Останутся только вакансии с указанной зарплатой в рублях за месяц.</small>
        )}
      </fieldset>
      <label>
        Радиус от метро
        <select
          value={draft.radius}
          disabled={busy}
          onChange={(e) => setDraft({ ...draft, radius: Number(e.target.value) })}
        >
          {[300, 500, 750, 1000, 1500, 2000, 3000, 5000].map((r) => (
            <option key={r} value={r}>
              {r} м
            </option>
          ))}
        </select>
        <small>Ближе к выбранным станциям — выше в ленте.</small>
      </label>
      <ErrorLine text={error} />
      <button className="btn dark" disabled={busy}>
        Применить
      </button>
      {(current.min || current.max || draft.min || draft.max) && (
        <button
          type="button"
          className="text-link"
          disabled={busy}
          onClick={() => {
            setError('')
            const reset = { ...draft, min: '', max: '' }
            setDraft(reset)
            onApply(reset)
          }}
        >
          Сбросить зарплату
        </button>
      )}
    </form>
  )
}
