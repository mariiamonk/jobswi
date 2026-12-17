import { useState, useEffect } from 'react'
import { messageOf, request } from '../api/client'

// Изменение адреса сбрасывает предыдущую выдачу. Поздний ответ не заменит новую.
export function useData<T>(path: string | null) {
  const [version, setVersion] = useState(0)
  const [result, setResult] = useState<{
    path: string
    version: number
    data?: T
    error?: string
  }>()
  useEffect(() => {
    if (!path) return
    const controller = new AbortController()
    const { signal } = controller
    request<T>(path, { signal })
      .then((data) => {
        if (!signal.aborted) setResult({ path, version, data })
      })
      .catch((error) => {
        if (!signal.aborted) setResult({ path, version, error: messageOf(error) })
      })
    return () => controller.abort()
  }, [path, version])
  const current = result?.path === path && result.version === version ? result : undefined
  return {
    data: current?.data,
    error: current?.error,
    loading: !!path && !current,
    reload: () => setVersion((v) => v + 1),
  }
}
