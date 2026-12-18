import { useState, type FormEvent, type InputHTMLAttributes } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { ArrowLeft, ArrowRight, Eye, EyeOff, MailCheck, Check } from 'lucide-react'
import { request, saveToken, messageOf, ApiError } from '../api/client'
import { Brand, ErrorLine } from '../components/UI'

const modes = {
  login: ['Вход', 'Войти', 'login'],
  register: ['Регистрация', 'Создать аккаунт', 'register'],
  request: ['Сброс пароля', 'Отправить ссылку', 'password-reset/request'],
  reset: ['Новый пароль', 'Сменить пароль', 'password-reset/confirm'],
}
type Mode = keyof typeof modes
function Password(props: InputHTMLAttributes<HTMLInputElement>) {
  const [visible, setVisible] = useState(false)
  return (
    <div className="password">
      <input {...props} type={visible ? 'text' : 'password'} required maxLength={128} />
      <button
        className="icon-btn"
        type="button"
        onClick={() => setVisible(!visible)}
        aria-pressed={visible}
        aria-label={visible ? 'Скрыть пароль' : 'Показать пароль'}
      >
        {visible ? <EyeOff /> : <Eye />}
      </button>
    </div>
  )
}
export default function AuthPage({ mode }: { mode: Mode }) {
  const [params] = useSearchParams()
  const verification = mode === 'login' ? params.get('verification') : null
  const linkFailed = verification === 'invalid' || verification === 'expired'
  const token = params.get('token')
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [done, setDone] = useState(false)
  const [resend, setResend] = useState(false)
  const [resent, setResent] = useState(false)
  const [heading, button, endpoint] = modes[mode]
  const confirm = mode === 'reset' || mode === 'register'
  const recovering = mode === 'request' || mode === 'reset'
  async function sendAgain() {
    setBusy(true)
    setError('')
    try {
      await request('/auth/resend-verification', {
        method: 'POST',
        public: true,
        body: { email: email.trim() },
      })
      setResent(true)
    } catch (err) {
      setError(messageOf(err))
    } finally {
      setBusy(false)
    }
  }
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy) return
    setError('')
    setResend(false)
    setResent(false)
    const form = new FormData(event.currentTarget)
    const password = String(form.get('password') ?? '')
    const name = String(form.get('name') ?? '').trim()
    if (mode === 'register' && !name) return setError('Укажи имя.')
    if (confirm && (password.trim().length < 12 || !/\p{L}/u.test(password)))
      return setError('Используй не менее 12 символов, включая буквы.')
    if (confirm && password !== form.get('confirm')) return setError('Пароли не совпадают.')
    const address = email.trim()
    const body =
      mode === 'register'
        ? { name, email: address, password }
        : mode === 'login'
          ? { email: address, password }
          : mode === 'request'
            ? { email: address }
            : { token, new_password: password }
    setBusy(true)
    try {
      const data = await request<{ access_token?: string }>('/auth/' + endpoint, {
        method: 'POST',
        body,
        public: true,
      })
      if (mode === 'login') {
        if (!data?.access_token) return setError('Не удалось начать сеанс. Попробуй войти снова.')
        saveToken(data.access_token)
        navigate('/profile', { replace: true })
      } else {
        if (mode === 'reset') saveToken(null)
        setDone(true)
      }
    } catch (err) {
      setError(messageOf(err))
      if (
        err instanceof ApiError &&
        ((mode === 'login' && err.message.includes('подтверд')) ||
          (mode === 'register' && [409, 502, 503].includes(err.status)))
      )
        setResend(true)
    } finally {
      setBusy(false)
    }
  }
  const again = resent ? (
    <p className="success-text" role="status">
      Запрос отправлен. Проверь почту.
    </p>
  ) : (
    <button type="button" className="text-link" disabled={busy} onClick={sendAgain}>
      Отправить письмо ещё раз
    </button>
  )
  return (
    <div className={'auth-page auth-' + mode}>
      <header className="wrap public-header">
        <Brand />
        <Link className="text-link" to={recovering ? '/login' : '/'}>
          <ArrowLeft />
          {recovering ? 'Ко входу' : 'На главную'}
        </Link>
      </header>
      <main className="wrap auth-layout">
        <section className="panel auth-box">
          {done ? (
            <div className="stack" role="status">
              {mode === 'reset' ? <Check /> : <MailCheck />}
              <h1>{mode === 'reset' ? 'Пароль изменён' : 'Проверь почту'}</h1>
              {mode === 'reset' ? (
                <p>Теперь можно войти с новым паролем.</p>
              ) : mode === 'register' ? (
                <p>
                  Отправили ссылку на <b>{email.trim()}</b>. Подтверди почту по ссылке из письма и
                  возвращайся сюда, чтобы войти.
                </p>
              ) : (
                <p>
                  Если аккаунт с адресом <b>{email.trim()}</b> существует, на него придёт ссылка для
                  смены пароля.
                </p>
              )}
              <Link to="/login" className="btn primary">
                Перейти ко входу <ArrowRight />
              </Link>
              {mode === 'register' && again}
              {mode === 'request' && (
                <button className="text-link" onClick={() => setDone(false)}>
                  Указать другую почту
                </button>
              )}
              <ErrorLine text={error} />
            </div>
          ) : mode === 'reset' && !token ? (
            <div className="stack">
              <h1>Ссылка неполная</h1>
              <p>Запроси новое письмо и перейди по ссылке из него.</p>
              <Link to="/password-reset" className="btn dark">
                Запросить ссылку
              </Link>
            </div>
          ) : (
            <>
              <h1>{heading}</h1>
              {verification === 'success' && (
                <p className="success-text" role="status">Почта подтверждена. Войди в JobSwi.</p>
              )}
              {linkFailed && (
                <p role="status">
                  {verification === 'expired' ? 'Срок ссылки истёк.' : 'Ссылка недействительна или уже использована.'}
                  {' '}Если почта уже подтверждена, войди. Иначе введи почту и запроси новое письмо.
                </p>
              )}
              {mode === 'request' && (
                <p>Укажи почту от аккаунта JobSwi. Пришлём ссылку для смены пароля.</p>
              )}
              <form onSubmit={submit} className="stack">
                {mode === 'register' && (
                  <label>
                    Имя
                    <input
                      required
                      name="name"
                      autoComplete="name"
                      maxLength={100}
                      placeholder="Как к тебе обращаться?"
                    />
                  </label>
                )}
                {mode !== 'reset' && (
                  <label>
                    Электронная почта
                    <input
                      type="email"
                      name="email"
                      placeholder="name@example.com"
                      autoComplete="email"
                      value={email}
                      onChange={(e) => {
                        setEmail(e.target.value)
                        setResend(false)
                      }}
                      required
                      maxLength={255}
                      readOnly={busy}
                    />
                  </label>
                )}
                {mode !== 'request' && (
                  <div className="field">
                    <div className="between">
                      <label htmlFor="password">
                        {mode === 'reset' ? 'Новый пароль' : 'Пароль'}
                      </label>
                      {mode === 'login' && (
                        <Link className="text-link" to="/password-reset">
                          Сбросить пароль
                        </Link>
                      )}
                    </div>
                    <Password
                      id="password"
                      name="password"
                      placeholder={confirm ? 'Минимум 12 символов' : 'Введи пароль'}
                      minLength={confirm ? 12 : 1}
                      autoComplete={confirm ? 'new-password' : 'current-password'}
                    />
                    {confirm && <small>12–128 символов с буквами. Попробуй несколько несвязанных слов.</small>}
                  </div>
                )}
                {confirm && (
                  <div className="field">
                    <label htmlFor="confirm">Повтори пароль</label>
                    <Password
                      id="confirm"
                      name="confirm"
                      minLength={12}
                      placeholder="Ещё раз"
                      autoComplete="new-password"
                    />
                  </div>
                )}
                <ErrorLine text={error} />
                {(resend || (linkFailed && email.trim())) && again}
                {mode === 'reset' && error && (
                  <Link className="text-link" to="/password-reset">
                    Запросить новую ссылку
                  </Link>
                )}
                <button type="submit" className="btn primary" disabled={busy}>
                  {busy ? 'Подожди…' : button} <ArrowRight />
                </button>
              </form>
              {!recovering && (
                <p className="switch-mode">
                  {mode === 'login' ? (
                    <>
                      Нет аккаунта? <Link to="/register">Зарегистрироваться</Link>
                    </>
                  ) : (
                    <>
                      Есть аккаунт? <Link to="/login">Войти</Link>
                    </>
                  )}
                </p>
              )}
            </>
          )}
        </section>
      </main>
    </div>
  )
}
