
import { useState, type InputHTMLAttributes } from 'react'
import './PasswordInput.css'

type PasswordInputProps = Omit<
  InputHTMLAttributes<HTMLInputElement>,
  'type'
>

export default function PasswordInput({
  className = '',
  ...props
}: PasswordInputProps) {
  const [isVisible, setIsVisible] = useState(false)

  return (
    <div className="password-input-wrap">
      <input
        {...props}
        type={isVisible ? 'text' : 'password'}
        className={`password-input ${className}`}
      />

      <button
        type="button"
        className="password-input-toggle"
        onClick={() => setIsVisible((value) => !value)}
        aria-label={isVisible ? 'Скрыть пароль' : 'Показать пароль'}
        aria-pressed={isVisible}
      >
        {isVisible ? (
          <svg viewBox="0 0 24 24" fill="none"
            stroke="currentColor" strokeWidth="1.8"
            strokeLinecap="round" strokeLinejoin="round">
            <path d="M3 3l18 18" />
            <path d="M10.6 10.6a2 2 0 002.8 2.8" />
            <path d="M9.9 5.1A11 11 0 0112 4.5c5 0 8.3 4.1 9.5 7.5a12 12 0 01-3.1 4.4" />
            <path d="M6.6 6.6A12 12 0 002.5 12c1.2 3.4 4.5 7.5 9.5 7.5 1.1 0 2.1-.2 3.1-.5" />
          </svg>
        ) : (
          <svg viewBox="0 0 24 24" fill="none"
            stroke="currentColor" strokeWidth="1.8"
            strokeLinecap="round" strokeLinejoin="round">
            <path d="M2.5 12s3.5-7 9.5-7 9.5 7 9.5 7-3.5 7-9.5 7-9.5-7-9.5-7z" />
            <circle cx="12" cy="12" r="3" />
          </svg>
        )}
      </button>
    </div>
  )
}
