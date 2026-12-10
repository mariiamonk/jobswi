import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'

import { getErrorMessage } from '../api/client'
import './PasswordResetPage.css'

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'

function PasswordResetRequestPage() {
  const [email, setEmail] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [isSubmitted, setIsSubmitted] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)
    setIsSubmitting(true)

    try {
      const response = await fetch(
        `${API_BASE_URL}/api/v1/auth/password-reset/request`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({ email: email.trim() }),
        },
      )

      if (!response.ok) {
        setError(
          await getErrorMessage(
            response,
            'Не удалось отправить запрос. Попробуй ещё раз.',
          ),
        )
        return
      }

      setIsSubmitted(true)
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
            ВОССТАНОВЛЕНИЕ ДОСТУПА
          </p>

          <h1>
            Вернём <span>доступ</span>
          </h1>

          <p className="auth-description">
            Укажи адрес электронной почты, который использовала
            при регистрации. Мы отправим ссылку для создания нового пароля.
          </p>
        </section>

        <section className="register-card" aria-labelledby="reset-request-title">
          {isSubmitted ? (
            <div className="register-success" role="status">
              <span className="success-mark" aria-hidden="true">
                ✓
              </span>

              <p className="form-eyebrow">ПРОВЕРЬ ПОЧТУ</p>
              <h2 id="reset-request-title">Письмо отправлено</h2>

              <p>
                Если аккаунт с адресом <strong>{email.trim()}</strong>{' '}
                существует, на него отправлена ссылка для восстановления.
                Проверь входящие сообщения и папку «Спам».
              </p>

              <Link className="auth-submit" to="/login">
                Вернуться ко входу
                <span aria-hidden="true">↗</span>
              </Link>
            </div>
          ) : (
            <>
              <div className="register-card-heading">
                <p className="form-eyebrow">НОВЫЙ ПАРОЛЬ</p>
                <h2 id="reset-request-title">Забыли пароль?</h2>
                <p>Отправим инструкцию на твою почту.</p>
              </div>

              <form className="register-form" onSubmit={handleSubmit}>
                <div className="form-field">
                  <label htmlFor="reset-email">Электронная почта</label>
                  <input
                    id="reset-email"
                    name="email"
                    type="email"
                    autoComplete="email"
                    placeholder="you@example.com"
                    value={email}
                    onChange={(event) => setEmail(event.target.value)}
                    maxLength={255}
                    required
                  />
                </div>

                {error && (
                  <p className="form-error" role="alert">
                    {error}
                  </p>
                )}

                <button
                  className="auth-submit"
                  type="submit"
                  disabled={isSubmitting}
                >
                  {isSubmitting ? 'Отправляем…' : 'Отправить ссылку'}
                  {!isSubmitting && <span aria-hidden="true">↗</span>}
                </button>

                <p className="form-footnote">
                  Вспомнила пароль? <Link to="/login">Вернуться ко входу</Link>
                </p>
              </form>
            </>
          )}
        </section>
      </main>

      <footer className="auth-footer">
        <span>© {new Date().getFullYear()} JOBSWI</span>
        <span>ВОЗВРАТ ДОСТУПА К АККАУНТУ</span>
      </footer>
    </div>
  )
}

export default PasswordResetRequestPage
