import { useState } from 'react'
import { api } from '../api.js'
import { useAuth } from '../auth.jsx'
import { Button, ErrorNote, Spinner, field } from '../components/ui.jsx'

export default function Auth() {
  const { signIn } = useAuth()
  const [mode, setMode] = useState('login')
  const [form, setForm] = useState({ name: '', email: '', password: '' })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })
  const registering = mode === 'register'

  async function submit(e) {
    e.preventDefault()
    setError('')
    if (registering && (form.password.length < 8 || !/[A-Za-z]/.test(form.password) || !/\d/.test(form.password))) {
      return setError('Password needs at least 8 characters with a letter and a number.')
    }
    setBusy(true)
    try {
      const data = registering ? await api.register(form) : await api.login({ email: form.email, password: form.password })
      signIn(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="grid min-h-screen md:grid-cols-[1.1fr_1fr]">
      <section className="hidden flex-col justify-between bg-ink p-12 text-white md:flex">
        <span className="font-display text-xl font-bold">Shortlist</span>
        <div>
          <h1 className="font-display text-5xl font-bold leading-[1.05]">Read 500 resumes before your coffee cools.</h1>
          <p className="mt-5 max-w-md text-white/70">
            Upload a batch, pick a role, and see candidates ranked by how many of the skills you asked for they actually have.
          </p>
          <div className="mt-8 flex items-center gap-1.5" aria-hidden="true">
            {[1, 1, 1, 0, 1, 0].map((on, i) => (
              <span key={i} className={`size-3.5 rounded-[3px] ${on ? 'bg-[#2fd3ad]' : 'border-2 border-[#ff7b8f]'}`} />
            ))}
            <span className="ml-3 text-sm text-white/60">4 of 6 required skills</span>
          </div>
        </div>
        <span className="text-sm text-white/50">Serverless on AWS</span>
      </section>
      <section className="flex items-center justify-center p-6">
        <form onSubmit={submit} className="w-full max-w-sm space-y-4" noValidate>
          <h2 className="font-display text-3xl font-bold">{registering ? 'Create your account' : 'Welcome back'}</h2>
          {registering && (
            <label className="block text-sm font-medium">Full name
              <input className={`${field} mt-1`} value={form.name} onChange={set('name')} autoComplete="name" required />
            </label>
          )}
          <label className="block text-sm font-medium">Email
            <input className={`${field} mt-1`} type="email" value={form.email} onChange={set('email')} autoComplete="email" required />
          </label>
          <label className="block text-sm font-medium">Password
            <input className={`${field} mt-1`} type="password" value={form.password} onChange={set('password')}
              autoComplete={registering ? 'new-password' : 'current-password'} required />
          </label>
          <ErrorNote>{error}</ErrorNote>
          <Button className="w-full" disabled={busy}>
            {busy && <Spinner />}{registering ? 'Create account' : 'Log in'}
          </Button>
          <p className="text-sm text-soft">
            {registering ? 'Already have an account?' : 'New here?'}{' '}
            <button type="button" className="font-semibold text-brand hover:text-brand-dark"
              onClick={() => { setMode(registering ? 'login' : 'register'); setError('') }}>
              {registering ? 'Log in' : 'Create an account'}
            </button>
          </p>
        </form>
      </section>
    </div>
  )
}
