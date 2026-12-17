// Миниатюры трёх действий. Цвет контура наследуется от текста.
export default function StepArt({ step }: { step: number }) {
  return (
    <svg
      viewBox="0 0 122 94"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {step === 0 ? (
        <g transform="rotate(-9 61 47)">
          <rect x="17" y="16" width="82" height="62" rx="10" fill="currentColor" />
          <rect x="14" y="12" width="82" height="62" rx="10" fill="#fffdf7" />
          <path d="M26 27h58M26 43h58M26 59h58" />
          <g fill="#ff7439">
            <circle cx="40" cy="27" r="6" />
            <circle cx="69" cy="43" r="6" />
            <circle cx="50" cy="59" r="6" />
          </g>
          <path d="m75 52 33 16-14 4 9 13-9 5-8-14-9 10z" fill="#ffda5f" />
        </g>
      ) : step === 1 ? (
        <g>
          <rect
            x="23"
            y="14"
            width="55"
            height="66"
            rx="7"
            fill="#a58af8"
            transform="rotate(-13 50 47)"
          />
          <rect
            x="35"
            y="12"
            width="55"
            height="67"
            rx="7"
            fill="currentColor"
            transform="rotate(6 62 45)"
          />
          <g transform="rotate(13 64 46)">
            <rect x="39" y="10" width="55" height="69" rx="7" fill="#fffdf7" />
            <path
              transform="translate(0 5)"
              d="M66 54C36 38 55 18 66 31 79 16 97 38 66 54Z"
              fill="#ff6a42"
            />
          </g>
        </g>
      ) : (
        <g transform="rotate(-8 61 47)">
          <path d="M14 71V23q0-7 7-7h27l9 10h39q7 0 7 7v40Z" fill="#fc8242" />
          <g transform="rotate(18 64 43)">
            <rect x="41" y="7" width="53" height="61" rx="5" fill="#fffdf7" />
          </g>
          <path d="m14 70 6-29q1-5 7-5h79q6 0 4 6l-9 32q-1 5-8 5H20q-9 0-6-9Z" fill="#ffda5f" />
          <circle cx="79" cy="63" r="19" fill="#b3ebbd" />
          <path d="m70 62 6 7 13-13" strokeWidth="4" />
        </g>
      )}
    </svg>
  )
}
