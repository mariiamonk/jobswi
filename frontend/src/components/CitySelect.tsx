import { useEffect, useState } from 'react'
import { apiFetch } from '../api/client'
import './CitySelect.css'

export type City = {
  id: string
  name: string
}

type CitySelectProps = {
  id: string
  value: City
  onChange: (city: City) => void
}

export default function CitySelect({
  id,
  value,
  onChange,
}: CitySelectProps) {
  const [cities, setCities] = useState<City[]>([])
  const [message, setMessage] = useState('')

  useEffect(() => {
    const query = value.name.trim()

    if (value.id || query.length < 2) {
      return
    }

    const controller = new AbortController()

    const timer = window.setTimeout(async () => {
      try {
        setMessage('Поиск городов...')

        const response = await apiFetch(
          `/api/v1/areas/cities?text=${encodeURIComponent(query)}`,
          { signal: controller.signal },
        )

        if (!response.ok) {
          throw new Error('Не удалось загрузить города')
        }

        const data = (await response.json()) as City[]

        if (!controller.signal.aborted) {
          setCities(data)
          setMessage(data.length ? '' : 'Города не найдены')
        }
      } catch {
        if (!controller.signal.aborted) {
          setCities([])
          setMessage('Не удалось загрузить города')
        }
      }
    }, 300)

    return () => {
      window.clearTimeout(timer)
      controller.abort()
    }
  }, [value.id, value.name])

  return (
    <div className="city-select">
      <input
        id={id}
        value={value.name}
        placeholder={
          value.id
            ? 'Уточни название города'
            : 'Начни вводить название города'
        }
        autoComplete="off"
        maxLength={100}
        onChange={(event) => {
          setCities([])
          setMessage('')

          onChange({
            id: '',
            name: event.target.value,
          })
        }}
      />

      {value.id && (
        <button
          type="button"
          className="city-clear"
          onClick={() => {
            setCities([])
            setMessage('')
            onChange({ id: '', name: '' })
          }}
        >
          Очистить
        </button>
      )}

      {!value.id && value.name.trim().length >= 2 && (
        <div className="city-options">
          {message && <p>{message}</p>}

          {cities.map((city) => (
            <button
              type="button"
              key={city.id}
              onClick={() => onChange(city)}
            >
              {city.name}
            </button>
          ))}
        </div>
      )}
    </div>
  )
}