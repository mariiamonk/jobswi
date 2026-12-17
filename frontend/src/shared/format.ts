import type { Salary, Status } from '../api/types'

export const platforms: Record<string, string> = {
  hh: 'hh.ru',
  trudvsem: 'Работа России',
  superjob: 'SuperJob',
  habr: 'Хабр Карьера',
  geekjob: 'GeekJob',
}
export const criteria: Record<string, string> = {
  metro: 'Метро',
  skills: 'Навыки',
  salary: 'Зарплата',
  experience: 'Опыт работы',
  work_format: 'Формат работы',
  schedule: 'График',
  employment: 'Занятость',
}
export const experience: Record<string, string> = {
  noExperience: 'Без опыта',
  between1And3: 'От 1 до 3 лет',
  between3And6: 'От 3 до 6 лет',
  moreThan6: 'Более 6 лет',
}
export const formats: Record<string, string> = {
  ON_SITE: 'На месте работодателя',
  REMOTE: 'Удалённо',
  HYBRID: 'Гибрид',
}
export const statuses: Record<Status, string> = {
  saved: 'Сохранена',
  planned: 'Планирую откликнуться',
  applied: 'Отклик отправлен',
  waiting: 'Жду ответа',
  interview: 'Собеседование',
  rejected: 'Отказ',
  offer: 'Оффер',
}
const ruble = new Intl.NumberFormat('ru-RU')
export function salary({ salary_from: from, salary_to: to, salary_currency: currency }: Salary) {
  const unit = ['RUR', 'RUB'].includes(currency ?? '') ? '₽' : (currency ?? '')
  if (from == null && to == null) return 'Зарплата не указана'
  const value =
    from == null
      ? 'до ' + ruble.format(to!)
      : to == null
        ? 'от ' + ruble.format(from)
        : from === to
          ? ruble.format(from)
          : ruble.format(from) + ' – ' + ruble.format(to)
  return (value + ' ' + unit).trim()
}
export function webUrl(url: string) {
  try {
    return ['https:', 'http:'].includes(new URL(url).protocol) ? url : undefined
  } catch {
    return undefined
  }
}
export function date(value: string | null, time = false) {
  if (!value) return '—'
  const d = new Date(value)
  if (Number.isNaN(d.getTime())) return '—'
  return d.toLocaleString('ru-RU', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    ...(time ? { hour: '2-digit', minute: '2-digit' } : {}),
  })
}
export function adminRole(role?: string) {
  return role === 'admin' || role === 'superadmin'
}
