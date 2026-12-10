import { useEffect, useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'

import { apiFetch, getErrorMessage } from '../api/client'
import './ProfilePage.css'

import CitySelect, { type City } from '../components/CitySelect'
import MetroSelect, { type MetroStation } from '../components/MetroSelect'

import SearchOptions, {
  emptySearchOptions,
  getSearchOptionsPayload,
  normalizePriorityOrder,
} from '../components/SearchOptions'

const CURRENT_YEAR = new Date().getFullYear()
type User = {
  id: number
  email: string
  role: string
  is_email_verified: boolean
  name: string | null
}

type Profile = {
  id: number
  user_id: number
  name: string | null
}

type SearchPreference = {
  id: number
  user_id: number
  position: string
  city_id: string | null
  city_name: string | null
  metro_stations: MetroStation[]
  salary_min: number | null
  salary_max: number | null
  experience: string | null
  work_format: string | null
  is_active: boolean
  name: string | null
  positions: string[]
  skills: string[]
  schedules: string[]
  employment_types: string[]
  priority_order: string[]
}

const experienceLabels: Record<string, string> = {
  noExperience: 'Без опыта',
  between1And3: 'От 1 года до 3 лет',
  between3And6: 'От 3 до 6 лет',
  moreThan6: 'Более 6 лет',
}

function ProfilePage() {
  const navigate = useNavigate()

  const [user, setUser] = useState<User | null>(null)
  const [profile, setProfile] = useState<Profile | null>(null)
  const [preferences, setPreferences] = useState<SearchPreference[]>([])

  const [name, setName] = useState('')
  const [position, setPosition] = useState('')
  const [isCreatingSearch, setIsCreatingSearch] = useState(false)
  const [city, setCity] = useState<City>({
    id: '',
    name: '',
  })
  const [metroStations, setMetroStations] = useState<MetroStation[]>([])

  const [searchOptions, setSearchOptions] = useState(
    emptySearchOptions,
  )

  const [editOptions, setEditOptions] = useState(
    emptySearchOptions,
  )
  const [experience, setExperience] = useState('')

  const [isLoading, setIsLoading] = useState(true)
  const [isSavingProfile, setIsSavingProfile] = useState(false)
  const [isSavingSearch, setIsSavingSearch] = useState(false)

  const [pageError, setPageError] = useState<string | null>(null)
  const [profileMessage, setProfileMessage] = useState<string | null>(null)
  const [searchMessage, setSearchMessage] = useState<string | null>(null)

  const [editingPreferenceId, setEditingPreferenceId] = useState<number | null>(null)

  const [editPosition, setEditPosition] = useState('')
  const [editCity, setEditCity] = useState<City>({
    id: '',
    name: '',
  })
  const [editMetroStations, setEditMetroStations] = useState<MetroStation[]>([])
  const [editExperience, setEditExperience] = useState('')
  const [editIsActive, setEditIsActive] = useState(true)

  const [isSavingEdit, setIsSavingEdit] = useState(false)
  const [deletingPreferenceId, setDeletingPreferenceId] =
    useState<number | null>(null)

  const [editMessage, setEditMessage] = useState<string | null>(null)

  useEffect(() => {
    if (!pageError) return

    const timerId = window.setTimeout(() => setPageError(null), 5000)
    return () => window.clearTimeout(timerId)
  }, [pageError])

  useEffect(() => {
    if (!profileMessage) return

    const timerId = window.setTimeout(
      () => setProfileMessage(null),
      5000,
    )
    return () => window.clearTimeout(timerId)
  }, [profileMessage])

  useEffect(() => {
    if (!searchMessage) return

    const timerId = window.setTimeout(
      () => setSearchMessage(null),
      5000,
    )
    return () => window.clearTimeout(timerId)
  }, [searchMessage])

  useEffect(() => {
    if (!editMessage) return

    const timerId = window.setTimeout(() => setEditMessage(null), 5000)
    return () => window.clearTimeout(timerId)
  }, [editMessage])

  useEffect(() => {
    let cancelled = false

    async function loadProfile() {
      setIsLoading(true)
      setPageError(null)

      try {
        const userResponse = await apiFetch('/api/v1/auth/me')

        if (userResponse.status === 401) {
          navigate('/login', { replace: true })
          return
        }

        if (!userResponse.ok) {
          throw new Error(
            await getErrorMessage(
              userResponse,
              'Не удалось загрузить данные аккаунта.',
            ),
          )
        }

        const currentUser = (await userResponse.json()) as User

        const [profileResponse, preferencesResponse] = await Promise.all([
          apiFetch('/api/v1/profiles/me'),
          apiFetch('/api/v1/search-preferences'),
        ])

        let currentProfile: Profile | null = null

        if (profileResponse.ok) {
          currentProfile = (await profileResponse.json()) as Profile
        } else if (profileResponse.status !== 404) {
          throw new Error(
            await getErrorMessage(
              profileResponse,
              'Не удалось загрузить профиль.',
            ),
          )
        }

        if (!preferencesResponse.ok) {
          throw new Error(
            await getErrorMessage(
              preferencesResponse,
              'Не удалось загрузить поисковые запросы.',
            ),
          )
        }

        const currentPreferences =
          (await preferencesResponse.json()) as SearchPreference[]

        if (cancelled) {
          return
        }

        setUser(currentUser)
        setProfile(currentProfile)
        setPreferences(currentPreferences)
        setName(currentProfile?.name ?? currentUser.name ?? '')
      } catch (error) {
        if (!cancelled) {
          setPageError(
            error instanceof Error
              ? error.message
              : 'Произошла неизвестная ошибка.',
          )
        }
      } finally {
        if (!cancelled) {
          setIsLoading(false)
        }
      }
    }

    void loadProfile()

    return () => {
      cancelled = true
    }
  }, [navigate])

  async function handleSaveProfile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setProfileMessage(null)
    setPageError(null)

    if (!name.trim()) {
      setPageError('Введи имя.')
      return
    }

    setIsSavingProfile(true)

    try {
      const response = await apiFetch('/api/v1/profiles/me', {
        method: profile ? 'PATCH' : 'POST',
        body: JSON.stringify({
          name: name.trim(),
        }),
      })

      if (!response.ok) {
        throw new Error(
          await getErrorMessage(
            response,
            'Не удалось сохранить профиль.',
          ),
        )
      }

      const updatedProfile = (await response.json()) as Profile

      setProfile(updatedProfile)
      setUser((currentUser) =>
        currentUser
          ? { ...currentUser, name: updatedProfile.name }
          : currentUser,
      )
      setName(updatedProfile.name ?? '')
      setProfileMessage('Профиль сохранён.')
    } catch (error) {
      setPageError(
        error instanceof Error
          ? error.message
          : 'Не удалось сохранить профиль.',
      )
    } finally {
      setIsSavingProfile(false)
    }
  }

  function startEditingPreference(preference: SearchPreference) {
    setIsCreatingSearch(false)
    setEditingPreferenceId(preference.id)
    setEditPosition(preference.position)
    setEditCity({
      id: preference.city_id ?? '',
      name: preference.city_name ?? '',
    })
    setEditMetroStations(preference.metro_stations ?? [])
    setEditExperience(preference.experience ?? '')
    setEditIsActive(preference.is_active)
    setEditOptions({
      name: preference.name ?? '',
      positionsText: (preference.positions ?? [])
        .filter((item) => item !== preference.position)
        .join(', '),
      skillsText: (preference.skills ?? []).join(', '),
      workFormat: preference.work_format ?? '',
      schedules: preference.schedules ?? [],
      employmentTypes: preference.employment_types ?? [],
      priorityOrder: normalizePriorityOrder(preference.priority_order ?? []),
    })
    setEditMessage(null)
    setSearchMessage(null)
  }

  async function handleUpdateSearch(
    event: FormEvent<HTMLFormElement>,
    preferenceId: number,
  ) {
    event.preventDefault()
    setEditMessage(null)
    if (!editPosition.trim()) {
      setEditMessage('Укажи желаемую должность.')
      return
    }
    if (editCity.name.trim() && !editCity.id) {
      setEditMessage('Выбери город из списка.')
      return
    }
    setIsSavingEdit(true)

    try {
      const response = await apiFetch(
        `/api/v1/search-preferences/${preferenceId}`,
        {
          method: 'PATCH',
          body: JSON.stringify({
            position: editPosition.trim(),
            city_id: editCity.id || null,
            city_name: editCity.name || null,
            metro_stations: editMetroStations,
            experience: editExperience || null,
            is_active: editIsActive,
            ...getSearchOptionsPayload(editOptions, editPosition),
          }),
        },
      )

      if (!response.ok) {
        throw new Error(
          await getErrorMessage(
            response,
            'Не удалось изменить поисковый запрос.',
          ),
        )
      }

      const updatedPreference =
        (await response.json()) as SearchPreference

      setPreferences((current) =>
        current.map((preference) =>
          preference.id === preferenceId
            ? updatedPreference
            : preference,
        ),
      )

      setEditingPreferenceId(null)
      setEditMessage(null)
      setSearchMessage('Поисковый запрос обновлён.')
    } catch (error) {
      setEditMessage(
        error instanceof Error
          ? error.message
          : 'Не удалось изменить поисковый запрос.',
      )
    } finally {
      setIsSavingEdit(false)
    }
  }

  async function handleDeleteSearch(preferenceId: number) {
    const confirmed = window.confirm(
      'Удалить этот поисковый запрос? Это действие нельзя отменить.',
    )

    if (!confirmed) {
      return
    }

    setDeletingPreferenceId(preferenceId)
    setSearchMessage(null)

    try {
      const response = await apiFetch(
        `/api/v1/search-preferences/${preferenceId}`,
        { method: 'DELETE' },
      )

      if (!response.ok) {
        throw new Error(
          await getErrorMessage(
            response,
            'Не удалось удалить поисковый запрос.',
          ),
        )
      }

      setPreferences((current) =>
        current.filter((preference) => preference.id !== preferenceId),
      )

      if (editingPreferenceId === preferenceId) {
        setEditingPreferenceId(null)
      }

      setSearchMessage('Поисковый запрос удалён.')
    } catch (error) {
      setPageError(
        error instanceof Error
          ? error.message
          : 'Не удалось удалить поисковый запрос.',
      )
    } finally {
      setDeletingPreferenceId(null)
    }
  }

  async function handleCreateSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSearchMessage(null)
    setPageError(null)

    if (!position.trim()) {
      setPageError('Укажи желаемую должность.')
      return
    }

    if (city.name.trim() && !city.id) {
      setPageError('Выбери город из списка.')
      return
    }
    setIsSavingSearch(true)

    try {
      const response = await apiFetch('/api/v1/search-preferences', {
        method: 'POST',
        body: JSON.stringify({
          position: position.trim(),
          city_id: city.id || null,
          city_name: city.name || null,
          metro_stations: metroStations,
          experience: experience || null,
          ...getSearchOptionsPayload(searchOptions, position),
        }),
      })

      if (!response.ok) {
        throw new Error(
          await getErrorMessage(
            response,
            'Не удалось создать поисковый запрос.',
          ),
        )
      }

      const createdPreference =
        (await response.json()) as SearchPreference

      setPreferences((current) => [...current, createdPreference])
      setPosition('')
      setCity({ id: '', name: '' })
      setExperience('')
      setMetroStations([])
      setSearchOptions(emptySearchOptions())
      setIsCreatingSearch(false)
      setSearchMessage('Поисковый запрос добавлен.')
    } catch (error) {
      setPageError(
        error instanceof Error
          ? error.message
          : 'Не удалось создать поисковый запрос.',
      )
    } finally {
      setIsSavingSearch(false)
    }
  }

  async function handleLogout() {
    try {
      await apiFetch('/api/v1/auth/logout', {
        method: 'POST',
      })
    } finally {
      sessionStorage.removeItem('access_token')
      navigate('/login', { replace: true })
    }
  }

  if (isLoading) {
    return (
      <div className="profile-page">
        <p className="profile-loading">Загружаем профиль…</p>
      </div>
    )
  }

  return (
    <div className="profile-page">
      <header className="profile-header">
        <Link className="brand" to="/" aria-label="Jobswi — главная">
          <span className="brand-word">
            job<span className="brand-accent">swi</span>
          </span>
        </Link>

        <nav className="profile-navigation">
          <Link to="/profile" aria-current="page">Профиль</Link>
          <Link to="/search">Поиск</Link>
          <Link to="/favorites">Избранное</Link>
          {(user?.role === 'admin' || user?.role === 'superadmin') && (
            <Link to="/admin">Администрирование</Link>
          )}
          <button type="button" onClick={handleLogout}>
            Выйти
          </button>
        </nav>
      </header>

      <main className="profile-main">
        <div className="profile-heading">
          <h1>
            Мой <span>профиль</span>
          </h1>

          <p>
            Управляй информацией о себе и настрой поиски вакансий.
          </p>
        </div>

        <div className="profile-toast-stack" aria-live="polite">
          {pageError && (
            <div className="profile-toast profile-toast-error" role="alert">
              <span>{pageError}</span>
              <button
                type="button"
                className="profile-toast-close"
                aria-label="Закрыть уведомление"
                onClick={() => setPageError(null)}
              >
                ×
              </button>
            </div>
          )}

          {profileMessage && (
            <div className="profile-toast profile-toast-success" role="status">
              <span>{profileMessage}</span>
              <button
                type="button"
                className="profile-toast-close"
                aria-label="Закрыть уведомление"
                onClick={() => setProfileMessage(null)}
              >
                ×
              </button>
            </div>
          )}

          {editMessage && (
            <div className="profile-toast profile-toast-error" role="alert">
              <span>{editMessage}</span>
              <button
                type="button"
                className="profile-toast-close"
                aria-label="Закрыть уведомление"
                onClick={() => setEditMessage(null)}
              >
                ×
              </button>
            </div>
          )}

          {searchMessage && (
            <div className="profile-toast profile-toast-success" role="status">
              <span>{searchMessage}</span>
              <button
                type="button"
                className="profile-toast-close"
                aria-label="Закрыть уведомление"
                onClick={() => setSearchMessage(null)}
              >
                ×
              </button>
            </div>
          )}
        </div>

        <div className={`profile-workspace${editingPreferenceId !== null ? ' is-editing-search' : ''}`}>
        <section className="profile-panel profile-account">
          <div className="panel-heading">
            <div>
              <h2>Личные данные</h2>
            </div>

            <span
              className={
                user?.is_email_verified
                  ? 'verification-badge verified'
                  : 'verification-badge'
              }
            >
              {user?.is_email_verified
                ? 'Почта подтверждена'
                : 'Почта не подтверждена'}
            </span>
          </div>

          <p className="profile-email">{user?.email}</p>

          <form className="profile-form" onSubmit={handleSaveProfile}>
            <div className="form-field">
              <label htmlFor="profile-name">Имя</label>
              <input
                id="profile-name"
                name="name"
                type="text"
                autoComplete="name"
                value={name}
                onChange={(event) => setName(event.target.value)}
                minLength={1}
                maxLength={100}
                required
              />
            </div>

            <button
              className="auth-submit profile-submit"
              type="submit"
              disabled={isSavingProfile}
            >
              {isSavingProfile ? 'Сохраняем…' : 'Сохранить профиль'}
            </button>

          </form>
        </section>

        <section className="profile-panel profile-searches">
          <div className="panel-heading">
            <div>
              <h2>Мои поиски</h2>
            </div>

            <span className="search-count">{preferences.length}</span>
          </div>

          <p className="panel-description">
            Создавай отдельные запросы для разных карьерных целей.
          </p>
          <div className="profile-search-toolbar">
            <button
              type="button"
              className="profile-create-button"
              aria-expanded={isCreatingSearch}
              aria-controls="new-search-panel"
              disabled={isSavingSearch || isSavingEdit}
              onClick={() => {
                setEditingPreferenceId(null)
                setIsCreatingSearch(!isCreatingSearch)
              }}
            >
              {isCreatingSearch ? '− Закрыть форму' : '+ Создать новый поиск'}
            </button>
            {preferences.some((item) => item.is_active) && (
              <Link className="profile-feed-link" to="/search">К вакансиям ↗</Link>
            )}
          </div>

          {preferences.length === 0 ? (
            <p className="empty-searches">
              Пока нет поисковых запросов. Создай первый, чтобы начать подбор вакансий.
            </p>
            ) : (
              <div className="search-list">
                {preferences.map((preference) => {
                  const isEditing = editingPreferenceId === preference.id

                  return (
                    <article
                      className={`search-item ${isEditing ? 'is-editing' : ''}`}
                      key={preference.id}
                    >
                      <div className="search-item-main">
                        <div className="search-item-icon" aria-hidden="true">
                          ↗
                        </div>

                        <div className="search-item-details">
                          <h3>{preference.name || preference.position}</h3>

                          {(preference.name || preference.positions?.length > 1) && (
                            <p>
                              {preference.positions?.length
                                ? preference.positions.join(', ')
                                : preference.position}
                            </p>
                          )}

                          <p>
                            {preference.city_name ||
                              (preference.city_id
                                ? 'Уточни название города'
                                : 'Город не указан')}

                            {preference.experience
                              ? ` · Опыт: ${
                                  experienceLabels[preference.experience] ||
                                  preference.experience
                                }`
                              : ''}
                          </p>

                          {preference.metro_stations?.length > 0 && (
                            <p>
                              Метро:{' '}
                              {preference.metro_stations
                                .map((station) => station.name)
                                .join(', ')}
                            </p>
                          )}

                          {preference.skills?.length > 0 && (
                            <p>Навыки: {preference.skills.join(', ')}</p>
                          )}
                        </div>

                        <span
                          className={
                            preference.is_active
                              ? 'search-status'
                              : 'search-status inactive'
                          }
                        >
                          {preference.is_active ? 'Активен' : 'Неактивен'}
                        </span>

                        <div className="search-item-actions">
                          <button
                            className="search-action"
                            type="button"
                            onClick={() => {
                              if (isEditing) {
                                setEditingPreferenceId(null)
                                setEditMessage(null)
                              } else {
                                startEditingPreference(preference)
                              }
                            }}
                          >
                            {isEditing ? 'Отмена' : 'Редактировать'}
                          </button>

                          <button
                            className="search-action search-action-danger"
                            type="button"
                            disabled={deletingPreferenceId === preference.id}
                            onClick={() => void handleDeleteSearch(preference.id)}
                          >
                            {deletingPreferenceId === preference.id
                              ? 'Удаляем…'
                              : 'Удалить'}
                          </button>
                        </div>
                      </div>

                      {isEditing && (
                        <form
                          className="search-edit-form"
                          onSubmit={(event) =>
                            void handleUpdateSearch(event, preference.id)
                          }
                        >
                          <div className="form-field">
                            <label htmlFor={`edit-position-${preference.id}`}>
                              Желаемая должность
                            </label>
                            <input
                              id={`edit-position-${preference.id}`}
                              value={editPosition}
                              onChange={(event) => setEditPosition(event.target.value)}
                              minLength={1}
                              maxLength={150}
                              required
                            />
                          </div>

                          <div className="form-field">
                            <label htmlFor={`edit-city-${preference.id}`}>
                              Город
                            </label>

                            <CitySelect
                              id={`edit-city-${preference.id}`}
                              value={editCity}
                              onChange={(newCity) => {
                                if (newCity.id !== editCity.id) {
                                  setEditMetroStations([])
                                }

                                setEditCity(newCity)
                              }}
                            />
                          </div>
                          <div className="form-field">
                            <label>Предпочтительные станции метро</label>

                            <MetroSelect
                              key={`${preference.id}-${editCity.id}`}
                              cityId={editCity.id}
                              value={editMetroStations}
                              onChange={setEditMetroStations}
                            />
                          </div>

                          <div className="form-field">
                            <label htmlFor={`edit-experience-${preference.id}`}>
                              Опыт работы
                            </label>
                            <select
                              id={`edit-experience-${preference.id}`}
                              value={editExperience}
                              onChange={(event) =>
                                setEditExperience(event.target.value)
                              }
                            >
                              <option value="">Не важно</option>
                              <option value="noExperience">Без опыта</option>
                              <option value="between1And3">От 1 до 3 лет</option>
                              <option value="between3And6">От 3 до 6 лет</option>
                              <option value="moreThan6">Более 6 лет</option>
                            </select>
                          </div>

                          <div className="form-field">
                            <label htmlFor={`edit-active-${preference.id}`}>
                              Состояние запроса
                            </label>
                            <select
                              id={`edit-active-${preference.id}`}
                              value={editIsActive ? 'active' : 'inactive'}
                              onChange={(event) =>
                                setEditIsActive(event.target.value === 'active')
                              }
                            >
                              <option value="active">Активен</option>
                              <option value="inactive">Приостановлен</option>
                            </select>
                          </div>

                          <SearchOptions
                            prefix={`edit-search-${preference.id}`}
                            value={editOptions}
                            onChange={setEditOptions}
                          />

                          <div className="search-edit-actions">
                            <button
                              className="search-action search-action-primary"
                              type="submit"
                              disabled={isSavingEdit}
                            >
                              {isSavingEdit ? 'Сохраняем…' : 'Сохранить изменения'}
                            </button>

                            <button
                              className="search-action"
                              type="button"
                              disabled={isSavingEdit}
                              onClick={() => {
                                setEditingPreferenceId(null)
                                setEditMessage(null)
                              }}
                            >
                              Отмена
                            </button>
                          </div>
                        </form>
                      )}
                    </article>
                  )
                })}
              </div>
            )}
        </section>
        {isCreatingSearch && (
          <section className="profile-panel new-search" id="new-search-panel">
            <div className="panel-heading">
              <h2>Новый поисковый запрос</h2>
              <button type="button" className="search-action" disabled={isSavingSearch} onClick={() => setIsCreatingSearch(false)}>Закрыть ×</button>
            </div>
            <p className="panel-description">Настрой условия поиска. Зарплату можно изменить прямо в ленте вакансий.</p>

            <form className="profile-form profile-create-form" onSubmit={handleCreateSearch}>
              <div className="form-field">
                <label htmlFor="search-position">Желаемая должность</label>
                <input
                  id="search-position"
                  name="position"
                  type="text"
                  placeholder="Например, Data Scientist"
                  value={position}
                  onChange={(event) => setPosition(event.target.value)}
                  minLength={1}
                  maxLength={150}
                  required
                />
              </div>

              <div className="form-field">
                <label htmlFor="search-city">Город</label>

                <CitySelect
                  id="search-city"
                  value={city}
                  onChange={(newCity) => {
                    if (newCity.id !== city.id) {
                      setMetroStations([])
                    }

                    setCity(newCity)
                  }}
                />
              </div>
              <div className="form-field">
                <label>Предпочтительные станции метро</label>

                <MetroSelect
                  key={city.id}
                  cityId={city.id}
                  value={metroStations}
                  onChange={setMetroStations}
                />
              </div>

              <div className="form-field">
                <label htmlFor="search-experience">Опыт работы</label>
                <select
                  id="search-experience"
                  name="experience"
                  value={experience}
                  onChange={(event) => setExperience(event.target.value)}
                >
                  <option value="">Не важно</option>
                  <option value="noExperience">Без опыта</option>
                  <option value="between1And3">От 1 до 3 лет</option>
                  <option value="between3And6">От 3 до 6 лет</option>
                  <option value="moreThan6">Более 6 лет</option>
                </select>
              </div>

              <SearchOptions
                prefix="create-search"
                value={searchOptions}
                onChange={setSearchOptions}
              />

              <button
                className="auth-submit profile-submit"
                type="submit"
                disabled={isSavingSearch}
              >
                {isSavingSearch ? 'Добавляем…' : 'Добавить поиск'}
                {!isSavingSearch && (
                  <span aria-hidden="true">↗</span>
                )}
              </button>

            </form>
          </section>
        )}
        </div>
      </main>

      <footer className="profile-footer">
        <span>© {CURRENT_YEAR} JOBSWI</span>
        <Link to="/">На главную ↗</Link>
      </footer>
    </div>
  )
}

export default ProfilePage
