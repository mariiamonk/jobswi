const base = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/$/, '') + '/api/v1'
const key = 'access_token'
let refreshing: Promise<string | null> | null = null

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

export function messageOf(error: unknown) {
  return error instanceof ApiError
    ? error.message
    : 'Не удалось связаться с сервером. Проверь подключение и повтори попытку.'
}
export function saveToken(value: string | null) {
  if (value) sessionStorage.setItem(key, value)
  else sessionStorage.removeItem(key)
}

// Сервер меняет cookie при каждом обновлении. Параллельные запросы ждут один ответ.
function refresh() {
  if (!refreshing) {
    refreshing = fetch(base + '/auth/refresh', { method: 'POST', credentials: 'include' })
      .then(async (response) => {
        if (!response.ok && response.status !== 401 && response.status !== 403)
          throw new ApiError(response.status, 'Не удалось обновить сеанс. Попробуй ещё раз.')
        const token = response.ok ? (await response.json()).access_token : null
        saveToken(token)
        return token as string | null
      })
      .finally(() => {
        refreshing = null
      })
  }
  return refreshing
}

type Options = {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  body?: unknown
  signal?: AbortSignal
  public?: boolean
  optional?: boolean
}

export async function request<T = void>(path: string, options: Options = {}): Promise<T> {
  const { method = 'GET', body, signal } = options
  const send = (token: string | null) =>
    fetch(base + path, {
      method,
      signal,
      credentials: 'include',
      headers: {
        ...(token ? { Authorization: 'Bearer ' + token } : {}),
        ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}),
      },
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  const original = options.public ? null : sessionStorage.getItem(key)
  const token = options.public ? null : original || (await refresh())
  signal?.throwIfAborted()
  if (!options.public && !token) {
    if (!options.optional) window.dispatchEvent(new Event('session-expired'))
    throw new ApiError(401, 'Войди в аккаунт, чтобы продолжить.')
  }
  let result = await send(token)
  if (result.status === 401 && original) {
    const latest = sessionStorage.getItem(key)
    const next = latest !== original ? latest : await refresh()
    signal?.throwIfAborted()
    if (next) result = await send(next)
  }
  if (!result.ok) {
    if (result.status === 401 && !options.public && !options.optional) {
      saveToken(null)
      window.dispatchEvent(new Event('session-expired'))
    }
    const error = await result.json().catch(() => null)
    const detail = error?.detail ?? error?.message
    const text =
      typeof detail === 'string'
        ? detail
        : Array.isArray(detail)
          ? detail
              .map((field) => field?.msg)
              .filter(Boolean)
              .join(' ')
          : null
    throw new ApiError(result.status, text || 'Не удалось выполнить запрос. Попробуй ещё раз.')
  }
  if (result.status === 204) return undefined as T
  return result.json() as Promise<T>
}
