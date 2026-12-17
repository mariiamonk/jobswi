import { useEffect, useState } from 'react'
import { Check, ChevronDown, X } from 'lucide-react'
import type { City, Station } from '../../api/types'
import { useData } from '../../shared/useData'
import { SearchBox } from '../../components/UI'

export function CitySelect({ city, choose }: { city: City; choose: (value: City) => void }) {
  const [delayed, setDelayed] = useState('')
  const [open, setOpen] = useState(false)
  const [selected, setSelected] = useState(-1)
  const query = city.name.trim()
  const show = open && !city.id && query.length >= 2
  useEffect(() => {
    const timer = setTimeout(() => setDelayed(query), 300)
    return () => clearTimeout(timer)
  }, [query])
  const result = useData<City[]>(
    show && delayed === query ? '/areas/cities?text=' + encodeURIComponent(query) : null,
  )
  const options = result.data ?? []
  function select(item: City) {
    choose(item)
    setSelected(-1)
    setOpen(false)
  }
  return (
    <div className="field">
      <label htmlFor="city">Город</label>
      <div className="city-field">
        <input
          id="city"
          autoComplete="off"
          maxLength={100}
          value={city.name}
          placeholder="Начни вводить название"
          role="combobox"
          aria-autocomplete="list"
          aria-expanded={show}
          aria-controls={show ? 'cities' : undefined}
          aria-activedescendant={options[selected] ? 'city-' + selected : undefined}
          onFocus={() => setOpen(true)}
          onBlur={() => setOpen(false)}
          onChange={(event) => {
            setSelected(-1)
            setOpen(true)
            choose({ id: '', name: event.target.value })
          }}
          onKeyDown={(event) => {
            if (event.key === 'Escape' && show) {
              event.preventDefault()
              setOpen(false)
            }
            if (event.key === 'Enter' && options[selected]) {
              event.preventDefault()
              select(options[selected])
            }
            if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
              event.preventDefault()
              setOpen(true)
              const next = Math.max(
                0,
                Math.min(options.length - 1, selected + (event.key === 'ArrowDown' ? 1 : -1)),
              )
              setSelected(next)
              document.getElementById('city-' + next)?.scrollIntoView({ block: 'nearest' })
            }
          }}
        />
        {city.name && (
          <button
            type="button"
            className="icon-btn"
            aria-label="Очистить город"
            onClick={() => select({ id: '', name: '' })}
          >
            <X />
          </button>
        )}
        {show && (
          <div id="cities" className="city-list" role="listbox" aria-label="Подходящие города">
            {options.length ? (
              options.map((item, index) => (
                <button
                  type="button"
                  id={'city-' + index}
                  role="option"
                  aria-selected={selected === index}
                  key={item.id}
                  tabIndex={-1}
                  onMouseDown={(e) => e.preventDefault()}
                  onClick={() => select(item)}
                >
                  {item.name}
                </button>
              ))
            ) : (
              <small>{result.error || (!result.data ? 'Ищем города…' : 'Город не найден')}</small>
            )}
          </div>
        )}
      </div>
      {city.name && !city.id && <small>Выбери город из подсказок или очисти поле.</small>}
    </div>
  )
}

export function MetroSelect({
  cityId,
  value,
  onChange,
}: {
  cityId: string
  value: Station[]
  onChange: (items: Station[]) => void
}) {
  const { data, error, loading, reload } = useData<Station[]>(
    cityId ? '/areas/metro/' + encodeURIComponent(cityId) : null,
  )
  const [query, setQuery] = useState('')
  const matches =
    data?.filter((s) => s.name.toLowerCase().includes(query.trim().toLowerCase())) ?? []
  const active = (item: Station) => value.some((s) => s.id === item.id)
  const toggle = (item: Station) =>
    onChange(active(item) ? value.filter((s) => s.id !== item.id) : [...value, item])
  if (!cityId) return null
  return (
    <fieldset className="metro">
      <legend>Станции метро</legend>
      {value.length > 0 && (
        <div className="chips">
          {value.map((item) => (
            <button
              type="button"
              key={item.id}
              className="tag"
              aria-label={'Убрать ' + item.name}
              title={item.line_name}
              onClick={() => toggle(item)}
            >
              <i style={{ backgroundColor: '#' + item.color }} />
              {item.name}
              <X />
            </button>
          ))}
        </div>
      )}
      {error ? (
        <button className="text-link" type="button" onClick={reload}>
          Не удалось загрузить метро. Повторить
        </button>
      ) : loading ? (
        <small>Загружаем станции…</small>
      ) : !data?.length ? (
        <small>Нет доступных станций в этом городе.</small>
      ) : (
        <details>
          <summary>
            Выбрать станции ({value.length})<ChevronDown />
          </summary>
          <SearchBox label="Название станции" value={query} onChange={setQuery} />
          <div className="metro-list">
            {matches.map((item) => (
              <button
                type="button"
                key={item.id}
                aria-pressed={active(item)}
                onClick={() => toggle(item)}
              >
                <i style={{ backgroundColor: '#' + item.color }} />
                <span>
                  {item.name}
                  <small>{item.line_name}</small>
                </span>
                {active(item) && <Check />}
              </button>
            ))}
            {!matches.length && <small>Станции не найдены</small>}
          </div>
        </details>
      )}
    </fieldset>
  )
}
