import { useEffect, useState } from 'react'
import { apiFetch } from '../api/client'
import './MetroSelect.css'

export type MetroStation = {
  id: string
  name: string
  line_id: string
  line_name: string
  color: string
}

type MetroSelectProps = {
  cityId: string
  value: MetroStation[]
  onChange: (stations: MetroStation[]) => void
}

export default function MetroSelect({
  cityId,
  value,
  onChange,
}: MetroSelectProps) {
  const [stations, setStations] = useState<MetroStation[] | null>(null)
  const [query, setQuery] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    if (!cityId) {
      return
    }

    const controller = new AbortController()

    async function loadStations() {
      try {
        const response = await apiFetch(
          `/api/v1/areas/metro/${cityId}`,
          { signal: controller.signal },
        )

        if (!response.ok) {
          throw new Error('Не удалось загрузить метро')
        }

        const data = (await response.json()) as MetroStation[]

        if (!controller.signal.aborted) {
          setStations(data)
        }
      } catch {
        if (!controller.signal.aborted) {
          setError('Не удалось загрузить станции метро')
        }
      }
    }

    void loadStations()

    return () => controller.abort()
  }, [cityId])

  function removeStation(id: string) {
    onChange(value.filter((station) => station.id !== id))
  }

  function toggleStation(station: MetroStation) {
    const isSelected = value.some(
      (item) => item.id === station.id,
    )

    if (isSelected) {
      removeStation(station.id)
    } else {
      onChange([...value, station])
    }
  }

  const filteredStations = (stations ?? []).filter((station) =>
    station.name.toLowerCase().includes(query.trim().toLowerCase()),
  )

  if (!cityId) {
    return <p className="metro-message">Сначала выбери город.</p>
  }

  if (error) {
    return <p className="metro-message">{error}</p>
  }

  if (stations === null) {
    return <p className="metro-message">Загружаем станции метро…</p>
  }

  if (stations.length === 0) {
    return <p className="metro-message">Нет доступных станций метро.</p>
  }

  return (
    <div className="metro-select">
      <div className="metro-selected">
        {value.map((station) => (
          <button
            key={station.id}
            type="button"
            className="metro-chip"
            title={station.line_name}
            onClick={() => removeStation(station.id)}
          >
            <span
              className="metro-dot"
              style={{ backgroundColor: `#${station.color}` }}
            />
            {station.name}
            <span>×</span>
          </button>
        ))}
      </div>

      <details className="metro-dropdown">
        <summary>
          Выбрать станции ({value.length})
        </summary>

        <input
          value={query}
          placeholder="Название станции"
          aria-label="Поиск станции метро"
          onChange={(event) => setQuery(event.target.value)}
        />

        <div className="metro-options">
          {filteredStations.map((station) => (
            <button
              key={station.id}
              type="button"
              className="metro-option"
              aria-pressed={value.some(
                (item) => item.id === station.id,
              )}
              onClick={() => toggleStation(station)}
            >
              <span
                className="metro-dot"
                style={{ backgroundColor: `#${station.color}` }}
              />

              <span className="metro-option-info">
                <strong>{station.name}</strong>
                <small>{station.line_name}</small>
              </span>

              {value.some((item) => item.id === station.id) && (
                <span>✓</span>
              )}
            </button>
          ))}

          {filteredStations.length === 0 && (
            <p className="metro-message">Станции не найдены.</p>
          )}
        </div>
      </details>
    </div>
  )
}