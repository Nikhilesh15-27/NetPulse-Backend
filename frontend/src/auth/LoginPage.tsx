import { useState, type FormEvent } from 'react'
import { Activity, Eye, EyeOff, Layers3, LoaderCircle, LockKeyhole, Network, ShieldCheck } from 'lucide-react'
import { ApiError, isAborted } from '../api/client'
import { useAuth } from './AuthContext'
import './LoginPage.css'

export function LoginPage() {
  const { login, notice } = useAuth()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (isLoading) return
    setError(null)
    setIsLoading(true)
    try {
      await login({ username, password })
    } catch (failure) {
      if (!isAborted(failure)) {
        setError(failure instanceof ApiError && failure.status === 0
          ? failure.message
          : 'Unable to sign in. Check your credentials and try again.')
      }
    } finally {
      setPassword('')
      setIsLoading(false)
    }
  }

  return (
    <main className="login-page">
      <section className="login-story" aria-labelledby="login-brand-heading">
        <div className="login-brand"><span><Layers3 size={25} aria-hidden="true" /></span>netpulse<span className="login-brand-dot">.</span></div>
        <div className="login-story-content">
          <span className="login-eyebrow"><Activity size={17} aria-hidden="true" /> NETWORK INTELLIGENCE</span>
          <h1 id="login-brand-heading">Your network.<br /><span>One clear view.</span></h1>
          <p>Keep inventory, network health and device alerts in focus with your NetPulse workspace.</p>
          <div className="login-features"><span><Network size={20} aria-hidden="true" /> Connected insights</span><span><ShieldCheck size={20} aria-hidden="true" /> Role-based access</span></div>
        </div>
        <small>NETPULSE / NETWORK MONITORING</small>
      </section>
      <section className="login-panel" aria-labelledby="login-heading">
        <div className="login-card">
          <span className="login-lock"><LockKeyhole size={24} aria-hidden="true" /></span>
          <p className="login-kicker">WELCOME TO YOUR WORKSPACE</p>
          <h2 id="login-heading">Sign in to NetPulse</h2>
          <p className="login-description">Use the account provided by your administrator.</p>
          {notice && !error && <p className="login-notice" role="status">{notice}</p>}
          {error && <p id="login-error" className="login-error" role="alert">{error}</p>}
          <form onSubmit={submit} aria-busy={isLoading} aria-describedby={error ? 'login-error' : undefined}>
            <label htmlFor="login-username">Username</label>
            <input id="login-username" name="username" autoComplete="username" value={username} onChange={(event) => setUsername(event.target.value)} maxLength={100} required disabled={isLoading} autoCapitalize="none" spellCheck={false} />
            <label htmlFor="login-password">Password</label>
            <div className="login-password">
              <input id="login-password" name="password" type={showPassword ? 'text' : 'password'} autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} maxLength={1024} required disabled={isLoading} />
              <button type="button" aria-label={showPassword ? 'Hide password' : 'Show password'} aria-pressed={showPassword} aria-controls="login-password" onClick={() => setShowPassword((current) => !current)} disabled={isLoading}>
                {showPassword ? <EyeOff size={19} aria-hidden="true" /> : <Eye size={19} aria-hidden="true" />}
              </button>
            </div>
            <button className="login-submit" type="submit" disabled={isLoading}>
              {isLoading ? <><LoaderCircle className="spin" size={18} aria-hidden="true" /> Signing in...</> : 'Sign in'}
            </button>
          </form>
          <p className="login-footnote">For authorized users only. Your session is kept in memory and ends when you reload or close this page.</p>
        </div>
      </section>
    </main>
  )
}
