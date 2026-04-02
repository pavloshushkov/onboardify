import { Link, Navigate } from 'react-router-dom'
import { getAccessToken } from '../lib/api'

export function HomePage() {
  if (getAccessToken()) {
    return <Navigate to="/onboarding" replace />
  }
  return (
    <div className="panel">
      <h1>Onboardify</h1>
      <p className="lead">Complete registration and onboarding, then your application will be reviewed by an administrator.</p>
      <div className="actions">
        <Link to="/login" className="button primary">
          Sign in
        </Link>
        <Link to="/register" className="button">
          Register
        </Link>
      </div>
    </div>
  )
}
