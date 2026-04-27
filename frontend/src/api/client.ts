import { emitDebugEvent } from '../context/debugBus'

const BASE = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'

export class ApiError extends Error {
  readonly status: number
  readonly errorType: string
  readonly detail: string

  constructor(status: number, errorType: string, detail: string) {
    super(detail)
    this.name = 'ApiError'
    this.status = status
    this.errorType = errorType
    this.detail = detail
  }
}

export async function request<T>(
  method: string,
  path: string,
  body?: unknown,
  extraHeaders?: Record<string, string>,
): Promise<T> {
  const url = `${BASE}${path}`
  const start = performance.now()

  const res = await fetch(url, {
    method,
    headers: {
      ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}),
      ...extraHeaders,
    },
    ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
  })

  const latencyMs = Math.round(performance.now() - start)
  let responseBody: unknown
  try {
    responseBody = await res.json()
  } catch {
    responseBody = null
  }

  emitDebugEvent({ method, url, status: res.status, latencyMs, requestHeaders: extraHeaders, requestBody: body, responseBody })

  if (!res.ok) {
    const pd = responseBody as { type?: string; title?: string; detail?: string }
    throw new ApiError(res.status, pd?.type ?? 'unknown', pd?.detail ?? pd?.title ?? 'Request failed')
  }

  return responseBody as T
}
