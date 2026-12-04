import assert from 'node:assert/strict'
import { afterEach, beforeEach, test } from 'node:test'
import { ApiError, createApiClient, isAborted } from '../src/api/client.ts'

const originalFetch = globalThis.fetch
const originalWindow = globalThis.window

beforeEach(() => {
  globalThis.window = { location: { origin: 'http://localhost:5173' } }
})

afterEach(() => {
  globalThis.fetch = originalFetch
  if (originalWindow === undefined) delete globalThis.window
  else globalThis.window = originalWindow
})

test('uses the Vite API prefix and never sends cookies or follows redirects', async () => {
  const controller = new AbortController()
  let request
  globalThis.fetch = async (url, options) => {
    request = { url: url.toString(), options }
    return Response.json({ id: 1 })
  }
  const api = createApiClient(controller.signal, 'unit-test-token')
  assert.deepEqual(await api.request('/auth/me'), { id: 1 })
  assert.equal(request.url, 'http://localhost:5173/api/auth/me')
  assert.equal(request.options.headers.get('Authorization'), 'Bearer unit-test-token')
  assert.equal(request.options.credentials, 'omit')
  assert.equal(request.options.redirect, 'error')
  assert.equal(request.options.cache, 'no-store')
})

test('public client strips caller authorization and preserves JSON bodies', async () => {
  globalThis.fetch = async (_url, options) => {
    assert.equal(options.headers.get('Authorization'), null)
    assert.equal(options.headers.get('Content-Type'), 'application/json')
    assert.equal(options.body, '{"username":"unit-test-user"}')
    return Response.json({ ok: true })
  }
  const api = createApiClient(new AbortController().signal)
  await api.request('/auth/login', {
    method: 'POST',
    headers: { Authorization: 'must-not-be-forwarded' },
    body: '{"username":"unit-test-user"}',
  })
})

test('rejects external URLs, protocol-relative URLs, and prefix traversal before fetch', async () => {
  let calls = 0
  globalThis.fetch = async () => { calls++; return Response.json({}) }
  const api = createApiClient(new AbortController().signal, 'unit-test-token')
  for (const path of ['https://untrusted.example/', '//untrusted.example/', '/../outside', '/%2e%2e/outside']) {
    await assert.rejects(api.request(path), /configured backend/)
  }
  assert.equal(calls, 0)
})

test('only 401 ends the session; 403 and 422 stay safe and keep the session', async () => {
  let unauthorized = 0
  const api = createApiClient(new AbortController().signal, 'unit-test-token', () => unauthorized++)
  for (const status of [403, 422, 401]) {
    globalThis.fetch = async () => Response.json({ detail: 'untrusted-response-marker' }, { status })
    await assert.rejects(api.request('/devices'), error =>
      error instanceof ApiError && error.status === status && !error.message.includes('untrusted-response-marker'),
    )
    assert.equal(unauthorized, status === 401 ? 1 : 0)
  }
})

test('network failures do not expose raw error details', async () => {
  globalThis.fetch = async () => { throw new Error('untrusted-network-marker') }
  const api = createApiClient(new AbortController().signal)
  await assert.rejects(api.request('/devices'), error =>
    error instanceof ApiError && error.status === 0 && !error.message.includes('untrusted-network-marker'),
  )
})

test('session cancellation ignores a late response and does not trigger unauthorized', async () => {
  const controller = new AbortController()
  let respond
  let unauthorized = 0
  globalThis.fetch = () => new Promise(resolve => { respond = resolve })
  const api = createApiClient(controller.signal, 'unit-test-token', () => unauthorized++)
  const pending = api.request('/devices')
  controller.abort()
  respond(Response.json({ detail: 'late response' }, { status: 401 }))
  await assert.rejects(pending, isAborted)
  assert.equal(unauthorized, 0)
})

test('caller cancellation does not abort other session requests', async () => {
  const sessionController = new AbortController()
  const callerController = new AbortController()
  let respond
  globalThis.fetch = () => new Promise(resolve => { respond = resolve })
  const api = createApiClient(sessionController.signal, 'unit-test-token')
  const pending = api.request('/devices?search=old', { signal: callerController.signal })
  callerController.abort()
  respond(Response.json([]))
  await assert.rejects(pending, isAborted)
  assert.equal(sessionController.signal.aborted, false)
  globalThis.fetch = async () => Response.json([])
  assert.deepEqual(await api.request('/devices?search=new'), [])
})

test('aborted sessions cannot start new requests', async () => {
  const controller = new AbortController()
  let calls = 0
  globalThis.fetch = async () => { calls++; return Response.json({}) }
  const api = createApiClient(controller.signal, 'unit-test-token')
  controller.abort()
  await assert.rejects(api.request('/devices'), isAborted)
  assert.equal(calls, 0)
})
