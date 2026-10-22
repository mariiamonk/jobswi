import { useEffect, useState } from 'react'

import './ScrollGear.css'

function ScrollGear() {
  const [scrollY, setScrollY] = useState(() => window.scrollY)

  useEffect(() => {
    const reducedMotion = window.matchMedia(
      '(prefers-reduced-motion: reduce)',
    )

    if (reducedMotion.matches) {
      return
    }

    let frameId = 0

    function handleScroll() {
      cancelAnimationFrame(frameId)

      frameId = requestAnimationFrame(() => {
        setScrollY(window.scrollY)
      })
    }

    window.addEventListener('scroll', handleScroll, {
      passive: true,
    })

    return () => {
      window.removeEventListener('scroll', handleScroll)
      cancelAnimationFrame(frameId)
    }
  }, [])

  const rotation = scrollY * 0.12

  return (
    <div className="scroll-gear" aria-hidden="true">
      <span className="scroll-gear__glow" />

      <svg
        className="scroll-gear__svg"
        viewBox="0 0 320 320"
        style={{ transform: `rotate(${rotation}deg)` }}
      >
        <mask id="gear-center-hole">
          <rect width="320" height="320" fill="white" />
          <circle cx="160" cy="160" r="96" fill="black" />
        </mask>

        <g
          fill="#a9afb0"
          opacity="0.23"
          mask="url(#gear-center-hole)"
        >
          <circle cx="160" cy="160" r="112" />

          {Array.from({ length: 26 }, (_, index) => (
            <rect
              key={index}
              x="154.5"
              y="35"
              width="15"
              height="30"
              rx="1.5"
              transform={`rotate(${index * 15} 160 160)`}
            />
          ))}
        </g>
      </svg>
    </div>
  )
}

export default ScrollGear