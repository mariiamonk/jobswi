import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { apiFetch } from './api/client'
import './App.css'

const CURRENT_YEAR = new Date().getFullYear()

const githubUrl = 'https://github.com/mariiamonk'
const contactEmail = 'marymonk098@gmail.com'

function HomePage() {
  const [isAuthenticated, setIsAuthenticated] = useState(false)

  useEffect(() => {
    let cancelled = false

    async function checkAuthentication() {
      try {
        // apiFetch проверит access token и при необходимости
        // попробует обновить его через refresh endpoint.
        const response = await apiFetch('/api/v1/auth/me')

        if (!cancelled) {
          setIsAuthenticated(response.ok)
        }
      } catch {
        if (!cancelled) {
          setIsAuthenticated(false)
        }
      }
    }

    void checkAuthentication()

    return () => {
      cancelled = true
    }
  }, [])
  return (
    <div className="site-shell" id="top">
      <header className="site-header">
        <a className="brand" href="#top" aria-label="Jobswi — главная">
          <span className="brand-word">
            job<span className="brand-accent">swi</span>
          </span>
        </a>

        <nav className="navigation" aria-label="Основная навигация">
          <a className="nav-link" href="#about">
            О нас
          </a>

          {!isAuthenticated && (
            <Link className="nav-link" to="/login">
              Вход
            </Link>
          )}

          <Link
            className="nav-register"
            to={isAuthenticated ? '/profile' : '/register'}
          >
            {isAuthenticated ? 'Вернуться в профиль' : 'Регистрация'}
            <span aria-hidden="true">↗</span>
          </Link>
        </nav>
      </header>

      <main>
        <section className="hero-section">
          <div className="hero-copy">
            <p className="eyebrow">
              <span className="eyebrow-line" />
              JOB SEARCH, YOUR WAY
            </p>

            <h1>
              Match your <span className="accent-text">next job</span>
            </h1>
            <p className="hero-description">
              Собери свои поисковые запросы и сравнивай вакансии по навыкам,
              зарплате и условиям работы.
            </p>

            <Link
              className="primary-button"
              to={isAuthenticated ? '/profile' : '/register'}
            >
              {isAuthenticated ? 'Перейти в профиль' : 'Get started'}
              <span aria-hidden="true">↗</span>
            </Link>

            <div className="hero-note">
              <span className="note-check" aria-hidden="true">
                ✓
              </span>
              Разные карьерные цели в одном месте
            </div>
          </div>

          <div
            className="hero-visual"
            role="img"
            aria-label="Демонстрационная карточка подходящей вакансии"
          >
            <div className="visual-grid" />
            <div className="visual-orbit visual-orbit-one" />
            <div className="visual-orbit visual-orbit-two" />
            <div className="visual-cross cross-one">+</div>
            <div className="visual-cross cross-two">+</div>

            <div className="match-card">
              <div className="match-card-header">
                <div className="mini-brand">
                  <span className="mini-brand-mark">J</span>
                  <div>
                    <b>JOBSWI</b>
                    <small>SMART MATCH</small>
                  </div>
                </div>
                <span className="more-dots" aria-hidden="true">
                  •••
                </span>
              </div>

              <div className="card-rule" />

              <p className="card-eyebrow">RECOMMENDED ROLE</p>

              <div className="job-heading">
                <div className="company-mark" aria-hidden="true">
                  ✳
                </div>
                <div>
                  <h2>Data Scientist</h2>
                  <p>Innovative team · Moscow</p>
                </div>
              </div>

              <div className="skill-list">
                <span>Python</span>
                <span>SQL</span>
                <span>Machine Learning</span>
              </div>

              <div className="score-block">
                <div className="score-info">
                  <span className="card-eyebrow">YOUR MATCH SCORE</span>
                  <strong>
                    92% <small>match</small>
                  </strong>
                </div>

                <div className="score-circle" aria-hidden="true">
                  <span>92</span>
                  <small>%</small>
                </div>
              </div>

              <div className="score-track">
                <span />
              </div>

              <div className="card-bottom">
                <span className="check-badge" aria-hidden="true">
                  ✓
                </span>
                <span>Skills align with your profile</span>
                <span className="card-arrow" aria-hidden="true">
                  ↗
                </span>
              </div>
            </div>

            <div className="floating-label">
              <span className="live-dot" />
              MATCH FOUND
            </div>

            <div className="floating-note">
              <span className="sparkle-icon" aria-hidden="true">
                ✳
              </span>
              <span>
                <b>Made for you</b>
                <small>More relevant opportunities</small>
              </span>
            </div>

            <div className="visual-caption">
              01 — PERSONALIZED DISCOVERY
            </div>
          </div>
        </section>

        <section className="about-section" id="about">
          <div className="section-index">
            01 <span>/</span> ABOUT JOBSWI
          </div>

          <div className="about-main">
            <h2>
              Не один поиск <span>на все случаи</span>
            </h2>
            <p>
              Jobswi помогает находить вакансии не только по названию
              должности, но и по навыкам, условиям работы и твоим
              предпочтениям.
            </p>
          </div>

          <div className="feature-row">
            <article className="feature-item">
              <span className="feature-number">01</span>
              <h3>Разные карьерные цели</h3>
              <p>
                Создавай и редактируй отдельные поисковые запросы.
              </p>
            </article>

            <article className="feature-item">
              <span className="feature-number">02</span>
              <h3>Условия на виду</h3>
              <p>
                Сравнивай зарплату, график и формат работы.
              </p>
            </article>

            <article className="feature-item">
              <span className="feature-number">03</span>
              <h3>Избранное и статусы</h3>
              <p>
                Сохраняй вакансии и отмечай, к каким хочешь вернуться.
              </p>
            </article>
          </div>
        </section>

        <section className="get-started-section" id="get-started">
          <div className="cta-kicker">
            <span className="live-dot" />
            YOUR NEXT STEP
          </div>

          <div className="cta-content">
            <h2>
              Наведи порядок <span>в поиске</span>
            </h2>
            <p>
              Собери нужные критерии в одном месте и возвращайся к интересным
              вакансиям, когда будет удобно.
            </p>
          </div>
          <Link
            className="cta-decoration"
            to={isAuthenticated ? '/profile' : '/register'}
            aria-label={
              isAuthenticated ? 'Перейти в профиль' : 'Зарегистрироваться'
            }
          >
            ↗
          </Link>
        </section>
      </main>

      <footer className="site-footer">
        <div className="footer-top">
          <div className="footer-brand-block">
            <a className="brand footer-brand" href="#top">
              <span className="brand-word">
                job<span className="brand-accent">swi</span>
              </span>
            </a>
            <p>Less chaos. More direction.</p>
          </div>

          <div className="footer-contacts">
            <a
              className="contact-link"
              href={githubUrl}
              target="_blank"
              rel="noreferrer"
            >
              <span className="contact-label">GITHUB</span>
              <span className="contact-value">
                mariiamonk <span aria-hidden="true">↗</span>
              </span>
            </a>

            <a className="contact-link" href={`mailto:${contactEmail}`}>
              <span className="contact-label">EMAIL</span>
              <span className="contact-value">
                {contactEmail} <span aria-hidden="true">↗</span>
              </span>
            </a>
          </div>
        </div>

        <div className="footer-bottom">
          <span>© {CURRENT_YEAR} JOBSWI</span>
        </div>
      </footer>
    </div>
  )
}

export default HomePage