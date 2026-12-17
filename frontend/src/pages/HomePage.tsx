import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowUpRight, MoveUp, Plus } from 'lucide-react'
import { request } from '../api/client'
import { Brand } from '../components/UI'
import './Riverside.css'

const profiles = [
  ['Стажировка', 'Аналитик данных', 'Без опыта', 'Python, SQL', 'Хочу совмещать работу с учёбой. В первую очередь смотрю на график и требования к опыту.'],
  ['У дома', 'Продавец-консультант', 'Сменный график', 'Метро «Сокол»', 'Хочу работать рядом с домом. Чем ближе магазин к моей станции, тем лучше.'],
  ['Удалённо', 'Графический дизайнер', 'От 1 года до 3 лет', 'Figma, Illustrator', 'Хочу работать из дома. Сначала смотрю на формат работы, потом на зарплату.'],
]
const questions = [
  ['Где вы берёте вакансии?', 'Основные источники — hh.ru и «Работа России». Если подключён SuperJob, его тоже можно выбрать в фильтрах. Кнопка «К источнику» открывает исходное объявление.'],
  ['Что значит процент на карточке?', 'Это оценка совпадения с твоим поиском. Например, если поставить опыт выше зарплаты, он сильнее повлияет на порядок карточек.'],
  ['Можно вести несколько поисков?', 'Да. Создай их в профиле и переключайся между ними в ленте. У каждого поиска свои настройки.'],
  ['Работодатель видит, что я сохранил вакансию?', 'Нет. Чтобы откликнуться, открой вакансию у источника. В избранном можно отметить, где уже ждёшь ответа.'],
]
export default function HomePage() {
  const [signedIn, setSignedIn] = useState(false)
  const [choice, setChoice] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    request('/auth/me', { optional: true, signal: controller.signal })
      .then(() => { if (!controller.signal.aborted) setSignedIn(true) })
      .catch(() => {})
    return () => controller.abort()
  }, [])
  const [, title, experience, skills, note] = profiles[choice]
  return (
    <div className="river" id="top">
      <main>
        <section className="sky">
          <header>
            <a href="#top" aria-label="JobSwi"><img src="/favicon.svg" alt="" width="40" height="38" /></a>
            <nav aria-label="На странице">
              <a href="#how">Поиски</a><a href="#faq">Вопросы</a><a href="#contacts">Контакты</a>
            </nav>
            <Link to={signedIn ? '/profile' : '/login'}>{signedIn ? 'Профиль' : 'Войти'} <ArrowUpRight size={17}/></Link>
          </header>
          <div className="mast">
            <h1>Job<span>Swi</span></h1>
            <p>Листай вакансии по одной.<br/>Сохраняй те, что зацепили.</p>
            <Link to={signedIn ? '/search' : '/register'}>{signedIn ? 'К вакансиям' : 'Начать поиск'} <ArrowUpRight size={19}/></Link>
          </div>
          <p className="caption">Вправо, чтобы <em>сохранить.</em><br/>Влево, чтобы пропустить.</p>
        </section>
        <div className="paper">
          <section id="how">
            <h2>Что ищем?</h2>
            <div className="samples" role="group" aria-label="Примеры поиска">
              {profiles.map(([label], i) => <button key={label} aria-pressed={i === choice} onClick={() => setChoice(i)}>{label}</button>)}
            </div>
            <article aria-live="polite" aria-atomic="true" data-choice={choice}>
              <div>
<h3>{title}</h3>
                <p>{note}</p>
              </div>
              <div className="lines">
                <div>{experience}</div><div>{skills}</div>
                <Link to={signedIn ? '/profile' : '/register'}>Настроить свой поиск <ArrowUpRight size={18}/></Link>
              </div>
            </article>
          </section>
          <section id="faq">
            <h2>Частые вопросы</h2>
            {questions.map(([q,a]) => <details key={q}><summary>{q}<Plus/></summary><p>{a}</p></details>)}
          </section>
          <footer id="contacts">
            <Brand/>
            <a href="mailto:marymonk098@gmail.com">marymonk098@gmail.com</a>
            <a href="https://github.com/mariiamonk" target="_blank" rel="noreferrer">GitHub ↗</a>
            <a href="#top" aria-label="Наверх"><MoveUp/></a>
          </footer>
        </div>
      </main>
    </div>
  )
}
