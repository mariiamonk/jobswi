import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, ArrowUpRight, Menu, X, Plus, MoveUp } from 'lucide-react'
import { request } from '../api/client'
import { Brand } from '../components/UI'
import StepArt from '../components/StepArt'

const year = new Date().getFullYear()
const steps = [
  [
    'Настрой поиск',
    'Укажи должности, навыки и город. Выбери, какие условия для тебя важнее всего.',
  ],
  [
    'Листай вакансии',
    'Смахни карточку вправо, чтобы сохранить вакансию, или влево, чтобы пропустить.',
  ],
  [
    'Следи за откликами',
    'Сохраняй вакансии в избранном и отмечай, где ждёшь ответа, а куда уже пригласили на собеседование.',
  ],
]
const answers = [
  [
    'Откуда берутся вакансии?',
    'Сейчас JobSwi получает вакансии с hh.ru через API HeadHunter. В дальнейшем планируем подключить и другие площадки. Из карточки можно перейти к оригиналу объявления.',
  ],
  [
    'Что означает процент совпадения?',
    'Он показывает, насколько предложение соответствует твоим предпочтениям. Чем выше критерий в списке приоритетов, тем сильнее он влияет на оценку. Если для оценки нет критериев, вместо процента появится прочерк.',
  ],
  [
    'Можно искать работу по нескольким направлениям?',
    'Да. В профиле можно создать несколько поисков, например для стажировки и для полной занятости. Переключайся между ними в ленте.',
  ],
  [
    'Как отправить отклик?',
    'Нажми «К источнику» и отправь отклик на сайте с вакансией. Затем отметь его статус в избранном JobSwi. Сохранение карточки само по себе ничего не отправляет работодателю.',
  ],
]
export default function HomePage() {
  const [signedIn, setSignedIn] = useState(false)
  const [open, setOpen] = useState(false)
  useEffect(() => {
    const controller = new AbortController()
    request('/auth/me', { optional: true, signal: controller.signal })
      .then(() => {
        if (!controller.signal.aborted) setSignedIn(true)
      })
      .catch(() => {})
    return () => controller.abort()
  }, [])
  const start = signedIn ? '/search' : '/register'
  return (
    <div id="top" className="landing">
      <header
        className="wrap public-header"
        onKeyDown={(e) => {
          if (e.key === 'Escape') setOpen(false)
        }}
      >
        <Brand />
        <nav
          id="links"
          className={'public-nav' + (open ? ' opened' : '')}
          aria-label="О сервисе"
          onClick={() => setOpen(false)}
        >
          <a href="#how">Как это работает</a>
          <a href="#faq">Вопросы</a>
          <a href="#contacts">Контакты</a>
        </nav>
        <div className="header-actions">
          {signedIn ? (
            <Link className="btn dark" to="/profile">
              Мой профиль <ArrowUpRight />
            </Link>
          ) : (
            <>
              <Link className="login-link" to="/login">
                Войти
              </Link>
              <Link className="btn dark" to="/register">
                Регистрация <ArrowUpRight />
              </Link>
            </>
          )}
          <button
            className="icon-btn menu-toggle"
            aria-label={open ? 'Закрыть меню' : 'Открыть меню'}
            aria-controls="links"
            aria-expanded={open}
            onClick={() => setOpen(!open)}
          >
            {open ? <X /> : <Menu />}
          </button>
        </div>
      </header>
      <main>
        <section className="wrap hero">
          <div className="hero-copy">
            <h1>
              Поиск работы <br />в пару{' '}
              <span>
                свайпов
                <svg viewBox="0 0 310 23" aria-hidden="true">
                  <path
                    d="M4 17Q118 -3 305 10Q173 6 80 20"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="5"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  />
                </svg>
              </span>
            </h1>
            <p>
              Укажи, что для тебя важно. JobSwi подберёт вакансии и покажет, насколько они тебе
              подходят.
            </p>
            <div className="hero-actions">
              <Link to={start} className="btn primary large">
                {signedIn ? 'К вакансиям' : 'Начать поиск'}
                <ArrowRight />
              </Link>
            </div>
          </div>
          <img
            className="hero-art"
            alt="Рыжий кот в наушниках выбирает вакансии на телефоне"
            src="/jobswi.webp"
            fetchPriority="high"
          />
        </section>
        <section className="wrap steps" id="how">
          <h2>Как это работает</h2>
          <ol>
            {steps.map(([title, text], i) => (
              <li key={title}>
                <div className="step-top">
                  <span>0{i + 1}</span>
                  <StepArt step={i} />
                </div>
                <h3>{title}</h3>
                <p>{text}</p>
              </li>
            ))}
          </ol>
        </section>
        <section className="wrap faq" id="faq">
          <h2>Частые вопросы</h2>
          <div>
            {answers.map(([question, answer]) => (
              <details key={question}>
                <summary>
                  {question}
                  <Plus />
                </summary>
                <p>{answer}</p>
              </details>
            ))}
          </div>
        </section>
      </main>
      <footer className="wrap landing-footer" id="contacts">
        <Brand />
        <span>© {year} JobSwi</span>
        <a href="mailto:marymonk098@gmail.com">marymonk098@gmail.com</a>
        <a href="https://github.com/mariiamonk" target="_blank" rel="noreferrer">
          GitHub <ArrowUpRight />
        </a>
        <a className="icon-btn" href="#top" aria-label="Наверх">
          <MoveUp />
        </a>
      </footer>
    </div>
  )
}
