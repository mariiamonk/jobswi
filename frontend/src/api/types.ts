export type User = {
  id: number
  email: string
  role: 'user' | 'admin' | 'superadmin'
  is_email_verified: boolean
  name: string | null
}
export type Profile = { id: number; name: string | null }
export type City = { id: string; name: string }
export type Station = City & { line_name: string; line_id: string; color: string }
export type Preference = {
  id: number
  name: string | null
  position: string
  positions: string[]
  skills: string[]
  city_id: string | null
  city_name: string | null
  metro_stations: Station[]
  experience: string | null
  work_format: string | null
  schedules: string[]
  employment_types: string[]
  priority_order: string[]
  is_active: boolean
  salary_min: number | null
  salary_max: number | null
}
export type Salary = {
  salary_from: number | null
  salary_to: number | null
  salary_currency: string | null
  salary_gross: boolean | null
}
export type Vacancy = Salary & {
  id: number
  name: string
  employer_name: string | null
  area_name: string | null
  url: string
  experience: string | null
  schedule: string | null
  employment: string | null
}
type StationDistance = {
  id: string
  name: string
  distance_m: number
  line?: string
  within: boolean
}
export type Card = Vacancy & {
  location?: {
    address: string
    nearby: StationDistance[]
    selected: StationDistance[]
    radius_m: number
    factor: number | null
    coordinates: { lat: number; lng: number } | null
  }
  salary_mode: string | null
  work_formats: { id: string; name: string }[]
  metro_stations: { station_id: string; station_name: string; hex_color?: string }[]
  key_skills: string[]
  description: string | null
  requirements: string
  responsibilities: string
  match_score: number | null
  matched_criteria: string[]
}
export type Decision = 'saved' | 'skipped'
export type Feed = { items: Card[]; has_more: boolean; next_page?: number; warning?: string }
export type Status =
  'saved' | 'planned' | 'applied' | 'waiting' | 'interview' | 'rejected' | 'offer'
export type Favorite = Vacancy & { is_open: boolean | null; status: Status; saved_at: string }
