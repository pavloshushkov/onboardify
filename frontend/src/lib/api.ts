const TOKEN_KEY = 'onboardify_access'
const REFRESH_KEY = 'onboardify_refresh'

export function getAccessToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function getRefreshToken(): string | null {
  return localStorage.getItem(REFRESH_KEY)
}

export function setTokens(access: string, refresh: string): void {
  localStorage.setItem(TOKEN_KEY, access)
  localStorage.setItem(REFRESH_KEY, refresh)
}

export function clearTokens(): void {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(REFRESH_KEY)
}

function apiUrl(path: string): string {
  const raw = import.meta.env.VITE_API_BASE?.replace(/\/$/, '') ?? ''
  const p = path.startsWith('/') ? path : `/${path}`
  if (raw) return `${raw}${p}`
  return `/api/v1${p}`
}

type Json = Record<string, unknown>
const RETRY_DELAYS_MS = [300, 700, 1200] as const

async function parseError(res: Response): Promise<string> {
  try {
    const data = (await res.json()) as Json
    const detail = data.detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail)) {
      return detail.map((d) => (typeof d === 'object' && d && 'string' in d ? String((d as { string?: string }).string) : JSON.stringify(d))).join('; ')
    }
    if (detail && typeof detail === 'object') return JSON.stringify(detail)
    return JSON.stringify(data)
  } catch {
    return res.statusText || 'Request failed'
  }
}

function duplicateFormData(original: FormData): FormData {
  const copy = new FormData()
  original.forEach((value, key) => {
    copy.append(key, value)
  })
  return copy
}

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => {
    window.setTimeout(resolve, ms)
  })
}

async function fetchWithBusyRetry(
  path: string,
  baseInit: RequestInit,
  makeBody: () => BodyInit | null | undefined,
): Promise<Response> {
  for (let attempt = 0; ; attempt += 1) {
    const res = await fetch(apiUrl(path), {
      ...baseInit,
      body: makeBody(),
      cache: 'no-store',
    })
    if (res.status !== 503 || attempt >= RETRY_DELAYS_MS.length) {
      return res
    }
    await sleep(RETRY_DELAYS_MS[attempt])
  }
}

export async function apiFetch(
  path: string,
  init: RequestInit & { skipAuth?: boolean } = {},
): Promise<Response> {
  const { skipAuth, ...rest } = init
  const headers = new Headers(rest.headers)
  if (!skipAuth) {
    const token = getAccessToken()
    if (token) headers.set('Authorization', `Bearer ${token}`)
  }

  const makeFirstBody = () =>
    rest.body instanceof FormData ? duplicateFormData(rest.body) : rest.body

  let res = await fetchWithBusyRetry(
    path,
    {
      ...rest,
      headers,
    },
    makeFirstBody,
  )

  if (res.status === 401 && !skipAuth && getRefreshToken()) {
    const refreshed = await tryRefresh()
    if (refreshed) {
      const retryHeaders = new Headers(rest.headers)
      retryHeaders.set('Authorization', `Bearer ${getAccessToken()}`)
      const makeRetryBody = () =>
        rest.body instanceof FormData ? duplicateFormData(rest.body) : rest.body
      res = await fetchWithBusyRetry(
        path,
        {
        ...rest,
          headers: retryHeaders,
        },
        makeRetryBody,
      )
    }
  }

  return res
}

async function tryRefresh(): Promise<boolean> {
  const refresh = getRefreshToken()
  if (!refresh) return false
  const res = await fetch(apiUrl('/auth/token/refresh/'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh }),
    cache: 'no-store',
  })
  if (!res.ok) {
    clearTokens()
    return false
  }
  const data = (await res.json()) as { access?: string }
  if (!data.access) {
    clearTokens()
    return false
  }
  localStorage.setItem(TOKEN_KEY, data.access)
  return true
}

export async function apiJson<T>(path: string, init?: RequestInit & { skipAuth?: boolean }): Promise<T> {
  const res = await apiFetch(path, init)
  if (!res.ok) throw new Error(await parseError(res))
  if (res.status === 204) return undefined as T
  return res.json() as Promise<T>
}
