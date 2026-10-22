import { useEffect, useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'

import { apiFetch, getErrorMessage } from '../api/client'
import './ProfilePage.css'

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
  salary_min: number | null
  salary_max: number | null
  experience: string | null
  work_format: string | null
  is_active: boolean
}

function ProfilePage() {
  const navigate = useNavigate()

  const [user, setUser] = useState<User | null>(null)
  const [profile, setProfile] = useState<Profile | null>(null)
  const [preferences, setPreferences] = useState<SearchPreference[]>([])

  const [name, setName] = useState('')
  const [position, setPosition] = useState('')
  const [cityId, setCityId] = useState('')
  const [experience, setExperience] = useState('')

  const [isLoading, setIsLoading] = useState(true)
  const [isSavingProfile, setIsSavingProfile] = useState(false)
  const [isSavingSearch, setIsSavingSearch] = useState(false)

  const [pageError, setPageError] = useState<string | null>(null)
  const [profileMessage, setProfileMessage] = useState<string | null>(null)
  const [searchMessage, setSearchMessage] = useState<string | null>(null)
  
  const [editingPreferenceId, setEditingPreferenceId] =useState<number | null>(null)

  const [editPosition, setEditPosition] = useState('')
  const [editCityId, setEditCityId] = useState('')
  const [editExperience, setEditExperience] = useState('')
  const [editIsActive, setEditIsActive] = useState(true)

  const [isSavingEdit, setIsSavingEdit] = useState(false)
  const [deletingPreferenceId, setDeletingPreferenceId] =
    useState<number | null>(null)

  const [editMessage, setEditMessage] = useState<string | null>(null)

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
      setProfileMessage('Введи имя.')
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
      setProfileMessage(
        error instanceof Error
          ? error.message
          : 'Не удалось сохранить профиль.',
      )
    } finally {
      setIsSavingProfile(false)
    }
  }

  function startEditingPreference(preference: SearchPreference) {
  setEditingPreferenceId(preference.id)
  setEditPosition(preference.position)
  setEditCityId(preference.city_id ?? '')
  setEditExperience(preference.experience ?? '')
  setEditIsActive(preference.is_active)
  setEditMessage(null)
  setSearchMessage(null)
}

async function handleUpdateSearch(
  event: FormEvent<HTMLFormElement>,
  preferenceId: number,
) {
  event.preventDefault()
  setEditMessage(null)
  setIsSavingEdit(true)

  try {
    const response = await apiFetch(
      `/api/v1/search-preferences/${preferenceId}`,
      {
        method: 'PATCH',
        body: JSON.stringify({
          position: editPosition.trim(),
          city_id: editCityId.trim() || null,
          experience: editExperience || null,
          is_active: editIsActive,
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
      setSearchMessage(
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
      setSearchMessage('Укажи желаемую должность.')
      return
    }

    setIsSavingSearch(true)

    try {
      const response = await apiFetch('/api/v1/search-preferences', {
        method: 'POST',
        body: JSON.stringify({
          position: position.trim(),
          city_id: cityId.trim() || null,
          experience: experience || null,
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
      setCityId('')
      setExperience('')
      setSearchMessage('Поисковый запрос добавлен.')
    } catch (error) {
      setSearchMessage(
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
          <Link to="/">Главная</Link>
          <button type="button" onClick={handleLogout}>
            Выйти
          </button>
        </nav>
      </header>

      <main className="profile-main">
        <div className="profile-heading">
          <p className="auth-eyebrow">
            <span className="eyebrow-line" />
            YOUR WORKSPACE
          </p>

          <h1>
            Мой <span>профиль</span>
          </h1>

          <p>
            Управляй информацией о себе и настрой поиски вакансий.
          </p>
        </div>

        {pageError && (
          <p className="profile-alert" role="alert">
            {pageError}
          </p>
        )}

        <section className="profile-panel">
          <div className="panel-heading">
            <div>
              <p className="form-eyebrow">ACCOUNT</p>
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

            {profileMessage && (
              <p className="profile-message" role="status">
                {profileMessage}
              </p>
            )}
          </form>
        </section>

        <section className="profile-panel">
          <div className="panel-heading">
            <div>
              <p className="form-eyebrow">YOUR SEARCHES</p>
              <h2>Мои поиски</h2>
            </div>

            <span className="search-count">
              {preferences.length}
            </span>
          </div>

          <p className="panel-description">
            Создавай отдельные запросы для разных должностей и городов.
          </p>

          {preferences.length === 0 ? (
  <p className="empty-searches">
    Пока нет поисковых запросов. Создай первый ниже.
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
                <h3>{preference.position}</h3>

                <p>
                  {preference.city_id
                    ? `ID города HH: ${preference.city_id}`
                    : 'Город не указан'}
                  {preference.experience
                    ? ` · Опыт: ${preference.experience}`
                    : ''}
                </p>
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
                    ID города HeadHunter
                  </label>
                  <input
                    id={`edit-city-${preference.id}`}
                    value={editCityId}
                    onChange={(event) => setEditCityId(event.target.value)}
                    maxLength={50}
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

                {editMessage && (
                  <p className="profile-alert" role="alert">
                    {editMessage}
                  </p>
                )}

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
          <div className="new-search">
            <h3>Новый поисковый запрос</h3>

            <form className="profile-form" onSubmit={handleCreateSearch}>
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
                <label htmlFor="search-city">ID города HeadHunter</label>
                <input
                  id="search-city"
                  name="cityId"
                  type="text"
                  placeholder="Например, 1"
                  value={cityId}
                  onChange={(event) => setCityId(event.target.value)}
                  maxLength={50}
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

              {searchMessage && (
                <p className="profile-message" role="status">
                  {searchMessage}
                </p>
              )}
            </form>
          </div>
        </section>
      </main>

      <footer className="profile-footer">
        <span>© {CURRENT_YEAR} JOBSWI</span>
        <Link to="/">На главную ↗</Link>
      </footer>
    </div>
  )
}

export default ProfilePage