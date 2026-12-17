import type { User, Vacancy } from '../../api/types'
export type AdminUser = User & {
  is_active: boolean
  created_at: string
  last_login_at: string | null
}
export type AdminJob = Pick<
  Vacancy,
  'id' | 'url' | 'name' | 'area_name' | 'employer_name' | 'experience'
> & {
  source: string
  external_id: string
  is_open: boolean | null
  is_hidden: boolean
  fetched_at: string
}
export type Audit = {
  id: number
  actor_email: string
  actor_role: string
  action: string
  target_type: string
  target_id: string | null
  target_label: string | null
  created_at: string
}
export type Stats = {
  total_users: number
  active_users: number
  blocked_users: number
  registrations_last_7_days: number
  users_logged_in_last_7_days: number
  total_vacancies: number
  open_vacancies: number
  closed_vacancies: number
  unknown_vacancies: number
  hidden_vacancies: number
  total_searches: number
}
export type Change = {
  title: string
  label: string
  target: string
  path: string
  method: 'DELETE' | 'POST' | 'PATCH'
  body?: unknown
  danger?: boolean
}
export type Section = 'users' | 'vacancies' | 'audit-logs'
export type Page<T> = { items: T[]; page: number; total: number; per_page: number }
