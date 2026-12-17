import { useState, useRef, useEffect, useId, useCallback, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import {
  X,
  CheckCircle2,
  AlertCircle,
  LoaderCircle,
  ArrowUpRight,
  Search,
  Trash2,
} from 'lucide-react'
import { NoticeContext } from '../shared/hooks'
import { webUrl } from '../shared/format'
import { messageOf } from '../api/client'

export function Brand() {
  return (
    <Link className="brand" to="/" aria-label="JobSwi, главная">
      <img src="/favicon.svg" alt="" width="42" height="38" />
      <span className="brand-word">
        Job<span>Swi</span>
      </span>
    </Link>
  )
}

export function Notices({ children }: { children: ReactNode }) {
  const [notice, setNotice] = useState<{ text: string; error: boolean }>()
  const show = useCallback((text: string, error = false) => setNotice({ text, error }), [])
  useEffect(() => {
    if (!notice) return
    const handle = window.setTimeout(() => setNotice(undefined), notice.error ? 6500 : 3000)
    return () => window.clearTimeout(handle)
  }, [notice])
  return (
    <NoticeContext.Provider value={show}>
      {children}
      {notice && (
        <div
          className={'toast' + (notice.error ? ' failure' : '')}
          role={notice.error ? 'alert' : 'status'}
        >
          {notice.error ? <AlertCircle /> : <CheckCircle2 />}
          <span>{notice.text}</span>
          <button
            className="icon-btn"
            type="button"
            aria-label="Закрыть уведомление"
            onClick={() => setNotice(undefined)}
          >
            <X />
          </button>
        </div>
      )}
    </NoticeContext.Provider>
  )
}

export function Loading({ children = 'Загружаем…' }: { children?: ReactNode }) {
  return (
    <div className="loading" role="status">
      <LoaderCircle className="spin" />
      {children}
    </div>
  )
}
export function Empty({
  title,
  children,
  error = false,
}: {
  title: string
  children?: ReactNode
  error?: boolean
}) {
  return (
    <div className="empty panel" role={error ? 'alert' : 'status'}>
      {error ? <AlertCircle /> : <img src="/favicon.svg" alt="" width="58" height="52" />}
      <h2>{title}</h2>
      {children}
    </div>
  )
}
export function Problem({ text, retry }: { text: string; retry: () => void }) {
  return (
    <Empty title="Не удалось загрузить данные" error>
      <p>{text}</p>
      <button className="btn dark" onClick={retry}>
        Повторить
      </button>
    </Empty>
  )
}
export function ErrorLine({ text }: { text?: string }) {
  return text ? (
    <p role="alert" className="error">
      <AlertCircle />
      {text}
    </p>
  ) : null
}
export function SourceLink({ url }: { url: string }) {
  const href = webUrl(url)
  return href ? (
    <a className="text-link" href={href} target="_blank" rel="noopener noreferrer">
      К источнику <ArrowUpRight />
    </a>
  ) : null
}
export function SearchBox({
  value,
  onChange,
  label,
  maxLength = 160,
}: {
  value: string
  onChange: (text: string) => void
  label: string
  maxLength?: number
}) {
  return (
    <label className="with-icon">
      <Search />
      <input
        type="search"
        aria-label={label}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        maxLength={maxLength}
        placeholder={label}
      />
    </label>
  )
}
export function Avatar({ name }: { name: string }) {
  const index = (name.codePointAt(0) ?? 0) % 4
  return (
    <span aria-hidden="true" className={'avatar tint-' + index}>
      {Array.from(name.trim())[0]?.toUpperCase() || 'J'}
    </span>
  )
}
export function Modal({
  title,
  onClose,
  children,
  busy = false,
  wide = false,
}: {
  title: string
  onClose: () => void
  children: ReactNode
  busy?: boolean
  wide?: boolean
}) {
  const ref = useRef<HTMLDialogElement>(null)
  const id = useId()
  useEffect(() => {
    const dialog = ref.current!
    dialog.showModal()
    return () => dialog.close()
  }, [])
  return (
    <dialog
      ref={ref}
      aria-labelledby={id}
      className={wide ? 'wide' : ''}
      onCancel={(e) => {
        e.preventDefault()
        if (!busy) onClose()
      }}
      onClick={(e) => {
        if (e.target === e.currentTarget && !busy && !wide) onClose()
      }}
    >
      <div className="modal-body">
        <div className="modal-head">
          <h2 id={id}>{title}</h2>
          <button
            type="button"
            disabled={busy}
            className="icon-btn"
            aria-label="Закрыть"
            onClick={onClose}
          >
            <X />
          </button>
        </div>
        {children}
      </div>
    </dialog>
  )
}
export function Confirm({
  title,
  children,
  label = 'Удалить',
  danger = true,
  onClose,
  action,
}: {
  title: string
  children: ReactNode
  label?: string
  danger?: boolean
  onClose: () => void
  action: () => Promise<void>
}) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function submit() {
    setBusy(true)
    try {
      await action()
      onClose()
    } catch (err) {
      setError(messageOf(err))
      setBusy(false)
    }
  }
  return (
    <Modal title={title} onClose={onClose} busy={busy}>
      <div className="modal-content">
        {children}
        <ErrorLine text={error} />
      </div>
      <div className="modal-foot">
        <button className="btn outline" disabled={busy} onClick={onClose}>
          Отмена
        </button>
        <button className={'btn ' + (danger ? 'danger' : 'dark')} disabled={busy} onClick={submit}>
          {label === 'Удалить' && <Trash2 />}
          {busy ? 'Сохраняем…' : label}
        </button>
      </div>
    </Modal>
  )
}
