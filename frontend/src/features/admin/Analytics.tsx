import { useState } from 'react'
import { request, messageOf } from '../../api/client'
import { useData } from '../../shared/useData'
import { useNotice } from '../../shared/hooks'
import { Problem, Loading } from '../../components/UI'
import './analytics.css'

type Source = {
  source: string
  name: string
  enabled: boolean
  inventory: number
  runs: number
  errors: number
  scanned: number
  returned: number
  shown: number
  details: number
  clicks: number
  saved: number
  skipped: number
  users: number
  avg_ms: number | null
  last: number | null
  last_error: [number, string] | null
  excluded: Record<string, number>
}
const reasons: Record<string, string> = {
  salary: 'Зарплата',
  city: 'Город',
  experience: 'Опыт',
  invalid: 'Неверные данные',
  missing_fields: 'Неполные данные',
  archived: 'Закрыты',
  duplicate: 'Повтор',
  cross_duplicate: 'На другой площадке',
  title: 'Должность',
  context: 'Специализация',
  hidden: 'Скрыты',
  seen: 'Уже просмотрены',
}
const when = (ts: number) =>
  new Date(ts * 1000).toLocaleString('ru-RU', { dateStyle: 'short', timeStyle: 'short' })
const percent = (n: number, d: number) =>
  d ? ((100 * n) / d).toLocaleString('ru-RU', { maximumFractionDigits: 1 }) + ' %' : '—'
export default function Analytics({
  revision,
  canExport,
}: {
  revision: number
  canExport: boolean
}) {
  const [days, setDays] = useState(7)
  const [busy, setBusy] = useState(false)
  const notify = useNotice()
  const { data, error, reload } = useData<{ users: number; sources: Source[] }>(
    '/admin/analytics?days=' + days + '&v=' + revision,
  )
  async function download() {
    setBusy(true)
    try {
      const result = await request<{ rows: unknown[]; truncated: boolean }>(
        '/admin/training-export?days=' + days,
        { method: 'POST' },
      )
      if (!result.rows.length) {
        notify('За этот период ещё нет показов.')
        return
      }
      const a = document.createElement('a')
      a.href = URL.createObjectURL(
        new Blob([result.rows.map((row) => JSON.stringify(row)).join('\n') + '\n'], {
          type: 'application/x-ndjson',
        }),
      )
      a.download = 'jobswi-' + days + 'd.jsonl'
      a.click()
      setTimeout(() => URL.revokeObjectURL(a.href), 30000)
      notify(
        result.truncated
          ? 'Скачаны последние 5 000 показов.'
          : 'Скачано строк: ' + result.rows.length,
      )
    } catch (e) {
      notify(messageOf(e), true)
    } finally {
      setBusy(false)
    }
  }
  return (
    <section className="panel analytics">
      <div className="analytics-head">
        <h2>Источники и действия в ленте</h2>
        <select
          aria-label="Период статистики"
          value={days}
          onChange={(e) => setDays(Number(e.target.value))}
        >
          {[1, 7, 30, 90].map((d) => (
            <option key={d} value={d}>
              {d === 1 ? 'За сутки' : 'За ' + d + ' дней'}
            </option>
          ))}
        </select>
      </div>
      {error ? (
        <Problem text={error} retry={reload} />
      ) : !data ? (
        <Loading />
      ) : (
        <>
          <p>
            Пользователей с показами за период — {data.users}. В базе учитываются открытые вакансии
            по последним данным.
          </p>
          <div className="source-list">
            {data.sources.map((s) => (
              <article key={s.source}>
                <h3>{s.name}</h3>
                <small>
                  {!s.enabled
                    ? 'Отключён'
                    : s.last
                      ? 'Последний поиск · ' + when(s.last)
                      : 'Пока нет запросов'}
                </small>
                <dl>
                  {Object.entries({
                    'В базе': s.inventory,
                    'Порций ленты': s.runs,
                    Ошибок: s.errors,
                    'Среднее время ленты': s.avg_ms === null ? '—' : Math.round(s.avg_ms) + ' мс',
                    'Проверено записей (с повторами)': s.scanned,
                    'В выдаче': s.returned,
                    Показано: s.shown,
                    'Открыли описание': s.details,
                    'К источнику': s.clicks,
                    Сохранили: s.saved,
                    Пропустили: s.skipped,
                    'Доля сохранений': percent(s.saved, s.shown),
                  }).map(([label, n]) => (
                    <div key={label}>
                      <dt>{label}</dt>
                      <dd>{n}</dd>
                    </div>
                  ))}
                </dl>
                {s.last_error && (
                  <p className="source-error">
                    Последняя ошибка · {when(s.last_error[0])} · {s.last_error[1]}
                  </p>
                )}
                <details>
                  <summary>Почему исключены</summary>
                  {Object.keys(s.excluded).length === 0
                    ? 'Нет исключений'
                    : Object.entries(s.excluded).map(([key, n]) => (
                        <p key={key}>
                          {reasons[key] || key} · {n}
                        </p>
                      ))}
                </details>
              </article>
            ))}
          </div>
          <small>
            В выдаче считаются карточки, отправленные браузеру. Доля сохранений считается от
            показов. Переход на площадку не подтверждает отклик.
          </small>
          {canExport && (
            <div>
              <button type="button" className="text-link" disabled={busy} onClick={download}>
                {busy ? 'Подготовка…' : 'Скачать показы для обучения · JSONL'}
              </button>
              <small>До 5 000 последних показов за период. Выгрузка записывается в журнал.</small>
            </div>
          )}
        </>
      )}
    </section>
  )
}
