import { useState } from 'react'
import './SearchOptions.css'

const priorityLabels: Record<string, string> = {
  metro: 'Станции метро',
  skills: 'Навыки',
  salary: 'Зарплата',
  experience: 'Опыт работы',
  work_format: 'Формат работы',
  schedule: 'График работы',
  employment: 'Тип занятости',
}

const scheduleLabels: Record<string, string> = {
  fullDay: 'Полный день',
  shift: 'Сменный график',
  flexible: 'Гибкий график',
  flyInFlyOut: 'Вахтовый метод',
}

const employmentLabels: Record<string, string> = {
  full: 'Полная занятость',
  part: 'Частичная занятость',
  project: 'Проектная работа',
  probation: 'Стажировка',
  volunteer: 'Волонтёрство',
}

export type SearchOptionsValue = {
  name: string
  positionsText: string
  skillsText: string
  workFormat: string
  schedules: string[]
  employmentTypes: string[]
  priorityOrder: string[]
}

export function normalizePriorityOrder(order: string[]) {
  const validOrder = order.filter(
    (item) => item in priorityLabels,
  )

  return [...new Set([
    ...validOrder,
    ...Object.keys(priorityLabels),
  ])]
}

export function emptySearchOptions(): SearchOptionsValue {
  return {
    name: '',
    positionsText: '',
    skillsText: '',
    workFormat: '',
    schedules: [],
    employmentTypes: [],
    priorityOrder: Object.keys(priorityLabels),
  }
}

function splitList(text: string): string[] {
  return [...new Set(
    text.split(',')
      .map((item) => item.trim())
      .filter(Boolean),
  )]
}

export function getSearchOptionsPayload(
  value: SearchOptionsValue,
  position: string,
) {
  return {
    name: value.name.trim() || null,
    positions: [...new Set([
      position.trim(),
      ...splitList(value.positionsText),
    ])],
    skills: splitList(value.skillsText),
    work_format: value.workFormat || null,
    schedules: value.schedules,
    employment_types: value.employmentTypes,
    priority_order: value.priorityOrder,
  }
}

type SearchOptionsProps = {
  prefix: string
  value: SearchOptionsValue
  onChange: (value: SearchOptionsValue) => void
}

export default function SearchOptions({
  prefix,
  value,
  onChange,
}: SearchOptionsProps) {
  const [dragIndex, setDragIndex] = useState<number | null>(null)

  function toggleOption(
    field: 'schedules' | 'employmentTypes',
    option: string,
  ) {
    const current = value[field]

    const updated = current.includes(option)
      ? current.filter((item) => item !== option)
      : [...current, option]

    onChange({
      ...value,
      [field]: updated,
    })
  }

  function movePriority(from: number, to: number) {
    const order = [...value.priorityOrder]

    if (to < 0 || to >= order.length) {
      return
    }

    const [item] = order.splice(from, 1)
    order.splice(to, 0, item)

    onChange({
      ...value,
      priorityOrder: order,
    })
  }

  return (
    <div className="search-options">
      <div className="form-field">
        <label htmlFor={`${prefix}-name`}>
          Название поиска
        </label>

        <input
          id={`${prefix}-name`}
          value={value.name}
          maxLength={100}
          placeholder="Например, Стажировка в IT"
          onChange={(event) => onChange({
            ...value,
            name: event.target.value,
          })}
        />
      </div>

      <div className="form-field">
        <label htmlFor={`${prefix}-positions`}>
          Дополнительные должности
        </label>

        <input
          id={`${prefix}-positions`}
          value={value.positionsText}
          placeholder="Data Analyst, ML Engineer"
          onChange={(event) => onChange({
            ...value,
            positionsText: event.target.value,
          })}
        />

        <small>Указывай должности через запятую.</small>
      </div>

      <div className="form-field">
        <label htmlFor={`${prefix}-skills`}>
          Мои навыки
        </label>

        <input
          id={`${prefix}-skills`}
          value={value.skillsText}
          placeholder="Python, SQL, Git"
          onChange={(event) => onChange({
            ...value,
            skillsText: event.target.value,
          })}
        />

        <small>Указывай навыки через запятую.</small>
      </div>

      <div className="form-field">
        <label htmlFor={`${prefix}-format`}>
          Формат работы
        </label>

        <select
          id={`${prefix}-format`}
          value={value.workFormat}
          onChange={(event) => onChange({
            ...value,
            workFormat: event.target.value,
          })}
        >
          <option value="">Не важно</option>
          <option value="ON_SITE">Офис</option>
          <option value="REMOTE">Удалённо</option>
          <option value="HYBRID">Гибрид</option>
        </select>
      </div>

      <fieldset className="search-option-group">
        <legend>График работы</legend>

        {Object.entries(scheduleLabels).map(([id, label]) => (
          <label key={id} className="search-option">
            <input
              type="checkbox"
              checked={value.schedules.includes(id)}
              onChange={() => toggleOption('schedules', id)}
            />
            {label}
          </label>
        ))}
      </fieldset>

      <fieldset className="search-option-group">
        <legend>Тип занятости</legend>

        {Object.entries(employmentLabels).map(([id, label]) => (
          <label key={id} className="search-option">
            <input
              type="checkbox"
              checked={value.employmentTypes.includes(id)}
              onChange={() => toggleOption('employmentTypes', id)}
            />
            {label}
          </label>
        ))}
      </fieldset>

      <div className="priority-section">
        <h3>Приоритеты поиска</h3>

        <p>
          Перетащи наиболее важные критерии наверх.
        </p>

        <div className="priority-list">
          {value.priorityOrder.map((criterion, index) => (
            <div
              key={criterion}
              className="priority-item"
              draggable
              onDragStart={(event) => {
                setDragIndex(index)
                event.dataTransfer.effectAllowed = 'move'
                event.dataTransfer.setData('text/plain', criterion)
              }}
              onDragOver={(event) => event.preventDefault()}
              onDragEnd={() => setDragIndex(null)}
              onDrop={(event) => {
                event.preventDefault()

                if (dragIndex !== null) {
                  movePriority(dragIndex, index)
                }

                setDragIndex(null)
              }}
            >
              <span className="priority-handle">⠿</span>
              <span className="priority-number">
                {index + 1}.
              </span>

              <span className="priority-label">
                {priorityLabels[criterion]}
              </span>

              <button
                type="button"
                aria-label={`Поднять: ${priorityLabels[criterion]}`}
                disabled={index === 0}
                onClick={() => movePriority(index, index - 1)}
              >
                ↑
              </button>

              <button
                type="button"
                aria-label={`Опустить: ${priorityLabels[criterion]}`}
                disabled={index === value.priorityOrder.length - 1}
                onClick={() => movePriority(index, index + 1)}
              >
                ↓
              </button>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}