import { type ReactNode } from 'react'
import { ArrowUpRight } from 'lucide-react'
import { date, webUrl, experience, platforms } from '../../shared/format'
import type { User } from '../../api/types'
import type { Change, AdminJob, AdminUser, Audit } from './types'

const roles: Record<string, string> = {
  user: 'Пользователь',
  admin: 'Администратор',
  superadmin: 'Суперадминистратор',
}
const actions: Record<string, string> = {
  training_export: 'Выгрузка данных для ранжирования',
  user_blocked: 'Блокировка пользователя',
  user_unblocked: 'Разблокировка пользователя',
  admin_promoted: 'Назначение администратора',
  admin_demoted: 'Снятие прав администратора',
  vacancy_hidden: 'Скрытие вакансии',
  vacancy_restored: 'Возврат вакансии в выдачу',
  vacancy_checked: 'Проверка вакансии',
}

type Row = { id: number; cells: ReactNode[] }
function Table({ head, rows }: { head: string[]; rows: Row[] }) {
  return (
    <table className="admin-table">
      <thead>
        <tr>
          {head.map((label) => (
            <th key={label} scope="col">
              {label}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <tr key={row.id}>
            {row.cells.map((cell, i) => (
              <td key={head[i]} data-label={head[i]}>
                <div>{cell}</div>
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  )
}
type Ask = (change: Change) => void

export function Users({ items, me, ask }: { items: AdminUser[]; me: User; ask: Ask }) {
  return (
    <Table
      head={['Пользователь', 'Роль', 'Регистрация', 'Последний вход', 'Статус', 'Действия']}
      rows={items.map((user) => {
        const path = '/admin/users/' + user.id
        const promote = user.role === 'user'
        const block = user.is_active
        return {
          id: user.id,
          cells: [
            <>
              <b>{user.name || 'Без имени'}</b>
              <small>{user.email}</small>
              {!user.is_email_verified && (
                <small className="danger-text">Почта не подтверждена</small>
              )}
            </>,
            roles[user.role] || user.role,
            date(user.created_at),
            user.last_login_at ? date(user.last_login_at, true) : 'Ещё не входил',
            <span key="status" className={'badge ' + (block ? 'green' : 'red')}>
              {block ? 'Активен' : 'Заблокирован'}
            </span>,
            <div key="actions" className="row-actions">
              {me.role === 'superadmin' && user.role === 'user' && (
                <button className="danger-text" onClick={()=>ask({
                  title:'Удалить аккаунт, поиски и избранное навсегда?', target:user.email,
                  path:path+'/purge', method:'DELETE', danger:true, label:'Удалить навсегда'
                })}>Удалить</button>
              )}
              {user.role === 'user' && user.id !== me.id && (
                <button
                  className={block ? 'danger-text' : ''}
                  onClick={() =>
                    ask({
                      title: block ? 'Заблокировать аккаунт?' : 'Восстановить доступ?',
                      label: block ? 'Заблокировать' : 'Восстановить',
                      target: user.email,
                      path: path + '/status',
                      method: 'PATCH',
                      body: { is_active: !block },
                      danger: block,
                    })
                  }
                >
                  {block ? 'Заблокировать' : 'Разблокировать'}
                </button>
              )}
              {me.role === 'superadmin' && user.role !== 'superadmin' && me.id !== user.id && (
                <button
                  disabled={promote && !user.is_active}
                  onClick={() =>
                    ask({
                      title: promote ? 'Назначить администратором?' : 'Снять права администратора?',
                      target: user.email,
                      label: promote ? 'Назначить' : 'Снять права',
                      path: path + '/role',
                      method: 'PATCH',
                      body: { role: promote ? 'admin' : 'user' },
                      danger: !promote,
                    })
                  }
                >
                  {promote ? 'Назначить админом' : 'Снять права'}
                </button>
              )}
              {(me.id === user.id ||
                user.role === 'superadmin' ||
                (user.role === 'admin' && me.role !== 'superadmin')) && (
                <small>{me.id === user.id ? 'Твой аккаунт' : 'Нет действий'}</small>
              )}
            </div>,
          ],
        }
      })}
    />
  )
}
export function Vacancies({
  purge,
  items,
  ask,
  check,
  pending,
}: {
  purge: boolean
  items: AdminJob[]
  ask: Ask
  check: (id: number) => void
  pending: number | null
}) {
  return (
    <Table
      head={['Вакансия', 'Компания и город', 'Опыт', 'Состояние', 'Проверка', 'Действия']}
      rows={items.map((job) => {
        const path = '/admin/vacancies/' + job.id
        const [label, color] = job.is_hidden
          ? ['Скрыта', 'purple']
          : job.is_open === true
            ? ['Актуальна', 'green']
            : job.is_open === false
              ? ['Закрыта', 'red']
              : ['Не проверена', '']
        return {
          id: job.id,
          cells: [
            <>
              <b>{job.name}</b>
              <small>
                ID {job.external_id} · {platforms[job.source] || job.source}
              </small>
              {webUrl(job.url) && (
                <a
                  className="text-link"
                  href={webUrl(job.url)}
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  Источник <ArrowUpRight />
                </a>
              )}
            </>,
            <>
              {job.employer_name || 'Не указана'}
              <small>{job.area_name || 'Город не указан'}</small>
            </>,
            job.experience ? experience[job.experience] || job.experience : 'Не указан',
            <span key="status" className={'badge ' + color}>
              {label}
            </span>,
            date(job.fetched_at, true),
            <div key="actions" className="row-actions">
              {purge && job.is_hidden && (
                <button className="danger-text" onClick={()=>ask({
                  title:'Удалить вакансию из базы и избранного всех пользователей? Возможен повторный импорт.',
                  target:job.name, path:path+'/purge', method:'DELETE', danger:true, label:'Удалить навсегда'
                })}>Удалить</button>
              )}
              {['hh', 'superjob', 'trudvsem'].includes(job.source) && (
                <button disabled={pending !== null} onClick={() => check(job.id)}>
                  {pending === job.id ? 'Проверяем…' : 'Проверить'}
                </button>
              )}
              <button
                disabled={pending !== null}
                className={job.is_hidden ? '' : 'danger-text'}
                onClick={() =>
                  ask({
                    title: job.is_hidden ? 'Вернуть в выдачу?' : 'Скрыть из выдачи?',
                    target: job.name,
                    label: job.is_hidden ? 'Вернуть' : 'Скрыть',
                    path: job.is_hidden ? path + '/restore' : path,
                    method: job.is_hidden ? 'POST' : 'DELETE',
                    danger: !job.is_hidden,
                  })
                }
              >
                {job.is_hidden ? 'Вернуть' : 'Скрыть'}
              </button>
            </div>,
          ],
        }
      })}
    />
  )
}
export function Logs({ items }: { items: Audit[] }) {
  return (
    <Table
      head={['Дата и время', 'Администратор', 'Действие', 'Объект']}
      rows={items.map((record) => ({
        id: record.id,
        cells: [
          date(record.created_at, true),
          <>
            {record.actor_email}
            <small>{roles[record.actor_role] ?? record.actor_role}</small>
          </>,
          actions[record.action] ?? record.action,
          <>
            {record.target_label || '—'}
            <small>
              {record.target_type === 'user' ? 'Пользователь' : 'Вакансия'}
              {record.target_id && ' · ID ' + record.target_id}
            </small>
          </>,
        ],
      }))}
    />
  )
}
