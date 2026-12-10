import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
const CURRENT_YEAR = new Date().getFullYear()

import { getErrorMessage } from '../api/client'
import './LoginPage.css'
import PasswordInput from '../components/PasswordInput'

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? ''

type LoginResponse = {
  access_token?: string
}

function LoginPage() {
  const navigate = useNavigate()

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)
    setIsSubmitting(true)

    try {
      const response = await fetch(
        `${API_BASE_URL}/api/v1/auth/login`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          credentials: 'include',
          body: JSON.stringify({
            email: email.trim(),
            password,
          }),
        },
      )

      if (!response.ok) {
        setError(
          await getErrorMessage(
            response,
            'Не удалось войти. Проверь почту и пароль.',
          ),
        )
        return
      }

      const result = (await response.json()) as LoginResponse

      if (!result.access_token) {
        setError('Сервер не вернул токен авторизации.')
        return
      }

      sessionStorage.setItem('access_token', result.access_token)
      navigate('/profile', { replace: true })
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

      <main className="auth-layout login-layout">
        <section className="auth-intro">
          <p className="auth-eyebrow">
            <span className="eyebrow-line" />
            WELCOME BACK
          </p>

          <h1>
            Продолжим <span>поиск</span>
          </h1>

          <p className="auth-description">
            Войди в аккаунт, чтобы вернуться к своим поисковым
            запросам и сохранённым вакансиям.
          </p>
        </section>

        <section className="register-card" aria-labelledby="login-title">
          <div className="register-card-heading">
            <p className="form-eyebrow">YOUR ACCOUNT</p>
            <h2 id="login-title">Вход в Jobswi</h2>
            <p>Введи данные, указанные при регистрации.</p>
          </div>

          <form className="register-form" onSubmit={handleSubmit}>
            <div className="form-field">
              <label htmlFor="login-email">Электронная почта</label>
              <input
                id="login-email"
                name="email"
                type="email"
                autoComplete="email"
                placeholder="you@example.com"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                required
              />
            </div>

            <div className="form-field">
              <div className="form-label-row">
                <label htmlFor="login-password">Пароль</label>
                <Link to="/password-reset">Забыли пароль?</Link>
              </div>
              <PasswordInput
                id="login-password"
                name="password"
                autoComplete="current-password"
                placeholder="Твой пароль"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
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
              {isSubmitting ? 'Входим…' : 'Войти'}
              {!isSubmitting && <span aria-hidden="true">↗</span>}
            </button>

            <p className="form-footnote">
              Ещё нет аккаунта? <Link to="/register">Зарегистрироваться</Link>
            </p>
          </form>
        </section>
      </main>

      <footer className="auth-footer">
        <span>© {CURRENT_YEAR} JOBSWI</span>
        <span>YOUR NEXT STEP</span>
      </footer>
    </div>
  )
}

export default LoginPage