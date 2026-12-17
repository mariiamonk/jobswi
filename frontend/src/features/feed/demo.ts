import type { Card, Decision, Favorite, Status } from '../../api/types'

// Демо изолировано от API и от настоящего избранного.
const base: Card = {
  id: 1,
  name: 'Аналитик данных',
  employer_name: 'Спектр',
  area_name: 'Москва',
  url: '',
  salary_from: 100000,
  salary_to: 140000,
  salary_currency: 'RUR',
  salary_gross: false,
  salary_mode: 'MONTH',
  experience: 'Без опыта',
  employment: 'Полная занятость',
  schedule: null,
  work_formats: [{ id: 'HYBRID', name: 'Гибрид' }],
  metro_stations: [{ station_id: '1', station_name: 'Динамо', hex_color: '4f995b' }],
  key_skills: ['Python', 'SQL', 'Pandas', 'Tableau'],
  description: null,
  responsibilities:
    'Изучать поведение пользователей в приложении, искать причины изменений в метриках и проверять гипотезы вместе с продуктовой командой.',
  requirements:
    'Знание SQL и Python, понимание основ статистики. Подойдут учебные проекты с реальными данными.',
  match_score: 92,
  matched_criteria: ['skills', 'work_format', 'metro', 'experience'],
}
const cards: Card[] = [
  base,
  {
    ...base,
    id: 2,
    name: 'Продуктовый аналитик',
    employer_name: 'Север',
    salary_from: 110000,
    salary_to: 165000,
    requirements: 'Опыт работы с данными от года, знание SQL и статистики.',
    experience: 'От 1 года до 3 лет',
    responsibilities:
      'Проектировать A/B-тесты и оценивать, как меняется конверсия на разных этапах заказа.',
    metro_stations: [],
    work_formats: [{ id: 'REMOTE', name: 'Удалённо' }],
    key_skills: ['SQL', 'A/B-тесты', 'Python'],
    match_score: 85,
    matched_criteria: ['skills'],
  },
  {
    ...base,
    id: 3,
    name: 'Стажёр в команду аналитики',
    salary_from: 65000,
    salary_to: null,
    employer_name: 'Бюро чисел',
    employment: 'Стажировка',
    metro_stations: [{ station_id: '2', station_name: 'Парк культуры', hex_color: 'c94435' }],
    responsibilities:
      'Подготовить отчёт по продажам и автоматизировать еженедельные выгрузки данных.',
    requirements: 'Базовые знания SQL и Excel.',
    key_skills: ['SQL', 'Excel'],
    match_score: 77,
    matched_criteria: ['skills', 'experience', 'work_format'],
  },
  {
    ...base,
    id: 4,
    name: 'Junior BI Analyst',
    salary_from: 85000,
    salary_to: 115000,
    employer_name: 'Точка отсчёта',
    work_formats: [{ id: 'ON_SITE', name: 'На месте работодателя' }],
    responsibilities:
      'Разрабатывать дашборды для бизнеса и проверять качество данных перед публикацией.',
    requirements: 'Опыт создания дашбордов в Power BI. Умение работать с таблицами.',
    key_skills: ['Power BI', 'Excel', 'SQL'],
    match_score: 69,
    matched_criteria: ['skills', 'experience', 'metro'],
  },
]
const key = 'jobswi.demo.v1'
type Choices = Record<number, { status: Status | 'skipped'; date: string }>
function read(): Choices {
  try {
    return JSON.parse(sessionStorage.getItem(key) || '{}') ?? {}
  } catch {
    return {}
  }
}
export function updateDemo(id: number, status: Status | Decision) {
  const choices = read()
  choices[id] = { status, date: choices[id]?.date ?? new Date().toISOString() }
  sessionStorage.setItem(key, JSON.stringify(choices))
}
export function resetDemo() {
  sessionStorage.removeItem(key)
}
export function demoFeed(min: string, max: string) {
  const choices = read()
  return cards.filter(
    (item) =>
      !choices[item.id] &&
      (!min || item.salary_to === null || item.salary_to >= Number(min)) &&
      (!max || item.salary_from === null || item.salary_from <= Number(max)),
  )
}
export function demoFavorites() {
  const choices = read()
  const items: Favorite[] = []
  for (const card of cards) {
    const choice = choices[card.id]
    if (choice && choice.status !== 'skipped')
      items.push({ ...card, status: choice.status, saved_at: choice.date, is_open: true })
  }
  return items.sort((a, b) => b.saved_at.localeCompare(a.saved_at))
}
