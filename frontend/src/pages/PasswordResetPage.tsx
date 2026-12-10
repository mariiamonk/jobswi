import { useState, type FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router-dom'

import { getErrorMessage } from '../api/client'
import './PasswordResetPage.css'

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'

function PasswordResetPage() {
  const [searchParams] = useSearchParams()
  const token = searchParams.get('token') ?? ''

  const [password, setPassword] = useState('')
  const [passwordConfirmation, setPasswordConfirmation] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [isSuccess, setIsSuccess] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)

    if (!token) {
      setError('В ссылке нет токена восстановления. Запроси новое письмо.')
      return
    }

    if (password !== passwordConfirmation) {
      setError('Пароли не совпадают.')
      return
    }

    setIsSubmitting(true)

    try {
      const response = await fetch(
        `${API_BASE_URL}/api/v1/auth/password-reset/confirm`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            token,
            new_password: password,
          }),
        },
      )

      if (!response.ok) {
        setError(
          await getErrorMessage(
            response,
            'Не удалось изменить пароль. Возможно, ссылка уже истекла.',
          ),
        )
        return
      }

      sessionStorage.removeItem('access_token')
      setIsSuccess(true)
      setPassword('')
      setPasswordConfirmation('')
    } catch {
      setError(
        'Не удалось связаться с сервером. Попробуй ещё раз позже.',
      )
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <div className="auth-page">
      <header className="auth-header">
        <Link className="brand" to="/" aria-label="Jobswi — главная">
          <span className="brand-word">
            job<span className="brand-accent">swi</span>
          </span>
        </Link>

        <Link className="auth-home-link" to="/login">
          <span aria-hidden="true">←</span> Ко входу
        </Link>
      </header>

      <main className="auth-layout password-reset-layout">
        <section className="auth-intro">
          <p className="auth-eyebrow">
            <span className="eyebrow-line" />
            НОВЫЙ ПАРОЛЬ
          </p>

          <h1>
            Снова <span>в аккаунте</span>
          </h1>

          <p className="auth-description">
            Придумай новый пароль. После его сохранения прежние сеансы
            завершатся, и войти можно будет только с новым паролем.
          </p>
        </section>

        <section className="register-card" aria-labelledby="reset-password-title">
          {isSuccess ? (
            <div className="register-success" role="status">
              <span className="success-mark" aria-hidden="true">
                ✓
              </span>

              <p className="form-eyebrow">ГОТОВО</p>
              <h2 id="reset-password-title">Пароль изменён</h2>

              <p>
                Теперь можно войти в Jobswi с новым паролем.
                Все предыдущие сеансы завершены.
              </p>

              <Link className="auth-submit" to="/login">
                Перейти ко входу
                <span aria-hidden="true">↗</span>
              </Link>
            </div>
          ) : (
            <>
              <div className="register-card-heading">
                <p className="form-eyebrow">ЗАЩИТА АККАУНТА</p>
                <h2 id="reset-password-title">Задать новый пароль</h2>
                <p>Используй не менее 12 символов.</p>
              </div>

              <form className="register-form" onSubmit={handleSubmit}>
                <div className="form-field">
                  <label htmlFor="new-password">Новый пароль</label>
                  <input
                    id="new-password"
                    name="newPassword"
                    type="password"
                    autoComplete="new-password"
                    placeholder="Минимум 12 символов"
                    value={password}
                    onChange={(event) => setPassword(event.target.value)}
                    minLength={12}
                    maxLength={128}
                    required
                    disabled={!token}
                  />
                </div>

                <div className="form-field">
                  <label htmlFor="new-password-confirmation">
                    Повтори новый пароль
                  </label>
                  <input
                    id="new-password-confirmation"
                    name="newPasswordConfirmation"
                    type="password"
                    autoComplete="new-password"
                    placeholder="Введи пароль ещё раз"
                    value={passwordConfirmation}
                    onChange={(event) =>
                      setPasswordConfirmation(event.target.value)
                    }
                    minLength={12}
                    maxLength={128}
                    required
                    disabled={!token}
                  />
                </div>

                {!token && (
                  <p className="form-error" role="alert">
                    В ссылке отсутствует токен. Запроси письмо для восстановления
                    ещё раз.
                  </p>
                )}

                {error && (
                  <p className="form-error" role="alert">
                    {error}
                  </p>
                )}

                <button
                  className="auth-submit"
                  type="submit"
                  disabled={isSubmitting || !token}
                >
                  {isSubmitting ? 'Сохраняем…' : 'Сохранить новый пароль'}
                  {!isSubmitting && <span aria-hidden="true">↗</span>}
                </button>

                <p className="form-footnote">
                  Ссылка не работает?{' '}
                  <Link to="/password-reset">Запросить новую</Link>
                </p>
              </form>
            </>
          )}
        </section>
      </main>

      <footer className="auth-footer">
        <span>© {new Date().getFullYear()} JOBSWI</span>
        <span>БЕЗОПАСНОСТЬ АККАУНТА</span>
      </footer>
    </div>
  )
}

export default PasswordResetPage
