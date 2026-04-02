import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { apiJson } from '../lib/api'

export function RegisterPage() {
  const navigate = useNavigate()
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  async function onSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    setError(null)
    const fd = new FormData(e.currentTarget)
    const body = {
      email: String(fd.get('email') ?? ''),
      password: String(fd.get('password') ?? ''),
      first_name: String(fd.get('first_name') ?? ''),
      last_name: String(fd.get('last_name') ?? ''),
      date_of_birth: String(fd.get('date_of_birth') ?? ''),
    }
    setLoading(true)
    try {
      await apiJson('/auth/register/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
        skipAuth: true,
      })
      navigate('/login', { replace: true, state: { registered: true } })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Registration failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="panel">
      <h1>Register</h1>
      <form onSubmit={onSubmit} className="form">
        <label>
          Email
          <input name="email" type="email" required autoComplete="email" />
        </label>
        <label>
          Password (min 8 characters)
          <input name="password" type="password" required minLength={8} autoComplete="new-password" />
        </label>
        <label>
          First name
          <input name="first_name" type="text" required autoComplete="given-name" />
        </label>
        <label>
          Last name
          <input name="last_name" type="text" required autoComplete="family-name" />
        </label>
        <label>
          Date of birth
          <input name="date_of_birth" type="date" required />
        </label>
        {error ? <p className="error">{error}</p> : null}
        <button type="submit" disabled={loading}>
          {loading ? 'Please wait…' : 'Create account'}
        </button>
      </form>
      <p className="muted">
        Already have an account? <Link to="/login">Sign in</Link>
      </p>
    </div>
  )
}
