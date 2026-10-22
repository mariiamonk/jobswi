const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'

type ErrorPayload = {
  detail?: string | Array<{ msg?: string }>
  message?: string
}

type TokenResponse = {
  access_token?: string
}

export async function getErrorMessage(
  response: Response,
  fallback: string,
): Promise<string> {
  const payload = (await response.json().catch(() => null)) as
    | ErrorPayload
    | null

  if (typeof payload?.detail === 'string') {
    return payload.detail
  }

  if (Array.isArray(payload?.detail)) {
    return payload.detail
      .map((item) => item.msg ?? 'Проверь введённые данные')
      .join(' ')
  }

  return payload?.message ?? fallback
}

export async function refreshAccessToken(): Promise<string | null> {
  try {
    const response = await fetch(
      `${API_BASE_URL}/api/v1/auth/refresh`,
      {
        method: 'POST',
        credentials: 'include',
      },
    )

    if (!response.ok) {
      sessionStorage.removeItem('access_token')
      return null
    }

    const payload = (await response.json()) as TokenResponse

    if (!payload.access_token) {
      sessionStorage.removeItem('access_token')
      return null
    }

    sessionStorage.setItem('access_token', payload.access_token)

    return payload.access_token
  } catch {
    return null
  }
}

export async function apiFetch(
  path: string,
  init: RequestInit = {},
): Promise<Response> {
  let token = sessionStorage.getItem('access_token')
  let refreshAttempted = false

  // Если токена нет, пробуем получить новый через refresh-cookie.
  if (!token) {
    token = await refreshAccessToken()
    refreshAttempted = true
  }

  async function sendRequest(accessToken: string | null) {
    const headers = new Headers(init.headers)

    if (init.body && !headers.has('Content-Type')) {
      headers.set('Content-Type', 'application/json')
    }

    if (accessToken) {
      headers.set('Authorization', `Bearer ${accessToken}`)
    } else {
      headers.delete('Authorization')
    }

    return fetch(`${API_BASE_URL}${path}`, {
      ...init,
      headers,
      credentials: 'include',
    })
  }

  let response = await sendRequest(token)

  // Если access token истёк, обновляем его и повторяем запрос один раз.
  if (response.status === 401 && !refreshAttempted) {
    token = await refreshAccessToken()

    if (token) {
      response = await sendRequest(token)
    }
  }

  return response
}