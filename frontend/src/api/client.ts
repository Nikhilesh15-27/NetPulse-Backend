// Vite strips /api before forwarding to the configured FastAPI backend.
const API_PREFIX = '/api'

export class ApiError extends Error {
  readonly status: number

  constructor(status: number) {
    const messages: Record<number, string> = {
      0: 'Unable to reach NetPulse. Check your connection and try again.',
      401: 'Your session has ended. Please sign in again.',
      403: 'You do not have permission to perform this action.',
      409: 'The record already exists. Refresh and try again.',
      422: 'Please check the entered values and try again.',
    }
    super(messages[status] ?? 'NetPulse could not complete the request. Please try again.')
    this.name = 'ApiError'
    this.status = status
  }
}

export function isAborted(error: unknown): boolean {
  return error instanceof DOMException && error.name === 'AbortError'
}

export function apiErrorMessage(error: unknown): string {
  return error instanceof ApiError
    ? error.message
    : 'NetPulse could not complete the request. Please try again.'
}

export type ApiClient = ReturnType<typeof createApiClient>

export function createApiClient(
  signal: AbortSignal,
  token?: string,
  onUnauthorized?: () => void,
) {
  return {
    signal,
    async request<T>(path: string, options: RequestInit = {}): Promise<T> {
      const base = new URL(API_PREFIX + '/', window.location.origin)
      const url = new URL(API_PREFIX + path, base)
      if (!path.startsWith('/') || path.startsWith('//')
        || url.origin !== base.origin || !url.pathname.startsWith(base.pathname)) {
        throw new Error('API requests must target the configured backend.')
      }

      const controller = new AbortController()
      const abort = () => controller.abort()
      const signals = [signal, options.signal].filter(
        (value): value is AbortSignal => value != null,
      )
      for (const source of signals) {
        source.addEventListener('abort', abort, { once: true })
        if (source.aborted) abort()
      }

      try {
        if (controller.signal.aborted) throw new DOMException('Request cancelled', 'AbortError')
        const headers = new Headers(options.headers)
        // Callers cannot forward arbitrary authorization headers or credentials.
        headers.delete('Authorization')
        if (token) headers.set('Authorization', `Bearer ${token}`)
        if (options.body) headers.set('Content-Type', 'application/json')
        const response = await fetch(url, {
          ...options,
          headers,
          signal: controller.signal,
          credentials: 'omit',
          redirect: 'error',
          cache: 'no-store',
        })
        if (controller.signal.aborted) throw new DOMException('Request cancelled', 'AbortError')
        if (response.status === 401) onUnauthorized?.()
        if (!response.ok) throw new ApiError(response.status)
        const data: T = await response.json()
        if (controller.signal.aborted) throw new DOMException('Request cancelled', 'AbortError')
        return data
      } catch (error) {
        if (controller.signal.aborted) throw new DOMException('Request cancelled', 'AbortError')
        if (error instanceof ApiError || isAborted(error)) throw error
        throw new ApiError(0)
      } finally {
        for (const source of signals) source.removeEventListener('abort', abort)
      }
    },
  }
}
