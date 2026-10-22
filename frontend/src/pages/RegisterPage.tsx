import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
const CURRENT_YEAR = new Date().getFullYear()
import './RegisterPage.css'

type RegisterApiResponse = {
  detail?: string | Array<{ msg?: string }>
  message?: string
}

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'

function RegisterPage() {
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [passwordConfirmation, setPasswordConfirmation] = useState('')

  const [error, setError] = useState<string | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [isSuccess, setIsSuccess] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)

    if (password !== passwordConfirmation) {
      setError('Пароли не совпадают.')
      return
    }

    setIsSubmitting(true)

    try {
      const response = await fetch(
        `${API_BASE_URL}/api/v1/auth/register`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            name: name.trim(),
            email: email.trim(),
            password,
          }),
        },
      )

      const result = (await response
        .json()
        .catch(() => null)) as RegisterApiResponse | null

      if (!response.ok) {
        const detail = result?.detail

        const message = Array.isArray(detail)
          ? detail.map((item) => item.msg ?? 'Проверьте данные').join(' ')
          : detail

        setError(
          message ||
            'Не удалось создать аккаунт. Проверь введённые данные.',
        )
        return
      }

      setIsSuccess(true)
    } catch {
      setError(
        'Не удалось связаться с сервером. Проверь, запущен ли backend.',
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

        <Link className="auth-home-link" to="/">
          <span aria-hidden="true">←</span> На главную
        </Link>
      </header>

      <main className="auth-layout">
        <section className="auth-intro">
          <p className="auth-eyebrow">
            <span className="eyebrow-line" />
            CREATE YOUR ACCOUNT
          </p>

          <h1>
            Начни с <span>своих целей</span>
          </h1>

          <p className="auth-description">
            Создай аккаунт, чтобы настраивать поиски,
            сохранять интересные вакансии и возвращаться к ним.
          </p>

          <div className="auth-points">
            <div className="auth-point">
              <span>01</span>
              <p>Заполни профиль</p>
            </div>

            <div className="auth-point">
              <span>02</span>
              <p>Создай свои поиски</p>
            </div>

            <div className="auth-point">
              <span>03</span>
              <p>Собирай подходящие вакансии</p>
            </div>
          </div>
        </section>

        <section className="register-card" aria-labelledby="register-title">
          {isSuccess ? (
            <div className="register-success" role="status">
              <span className="success-mark" aria-hidden="true">
                ✓
              </span>

              <p className="form-eyebrow">ACCOUNT CREATED</p>

              <h2 id="register-title">Проверь почту</h2>

              <p>
                Если регистрация прошла успешно, на указанный адрес
                отправлено письмо для подтверждения. Проверь входящие
                сообщения и папку «Спам».
              </p>

              <Link className="auth-submit" to="/">
                Вернуться на главную
                <span aria-hidden="true">↗</span>
              </Link>
            </div>
          ) : (
            <>
              <div className="register-card-heading">
                <p className="form-eyebrow">YOUR NEXT STEP</p>
                <h2 id="register-title">Создать аккаунт</h2>
                <p>Заполни поля, чтобы начать работу с Jobswi.</p>
              </div>

              <form className="register-form" onSubmit={handleSubmit}>
                <div className="form-field">
                  <label htmlFor="register-name">Имя</label>
                  <input
                    id="register-name"
                    name="name"
                    type="text"
                    autoComplete="name"
                    placeholder="Как к тебе обращаться"
                    value={name}
                    onChange={(event) => setName(event.target.value)}
                    minLength={1}
                    maxLength={100}
                    required
                  />
                </div>

                <div className="form-field">
                  <label htmlFor="register-email">Электронная почта</label>
                  <input
                    id="register-email"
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

                <div className="form-field">
                  <label htmlFor="register-password">Пароль</label>
                  <input
                    id="register-password"
                    name="password"
                    type="password"
                    autoComplete="new-password"
                    placeholder="Минимум 12 символов"
                    value={password}
                    onChange={(event) => setPassword(event.target.value)}
                    minLength={12}
                    maxLength={128}
                    required
                  />
                  <span className="field-hint">
                    Используй не менее 12 символов.
                  </span>
                </div>

                <div className="form-field">
                  <label htmlFor="register-password-confirmation">
                    Повтори пароль
                  </label>
                  <input
                    id="register-password-confirmation"
                    name="passwordConfirmation"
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
                  {isSubmitting ? 'Создаём аккаунт…' : 'Создать аккаунт'}
                  {!isSubmitting && (
                    <span aria-hidden="true">↗</span>
                  )}
                </button>

                <p className="form-footnote">
                    Уже есть аккаунт? <Link to="/login">Войти</Link>
                </p>
              </form>
            </>
          )}
        </section>
      </main>

      <footer className="auth-footer">
        <span>© {CURRENT_YEAR} JOBSWI</span>
        <span>CREATE YOUR OWN DIRECTION</span>
      </footer>
    </div>
  )
}

export default RegisterPage