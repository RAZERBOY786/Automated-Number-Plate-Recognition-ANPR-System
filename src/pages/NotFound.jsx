import { Link } from 'react-router-dom'

export default function NotFound() {
  return (
    <div className="card p-10 text-center">
      <p className="text-sm font-medium text-brand">404</p>
      <h2 className="mt-2 text-2xl font-semibold text-navy dark:text-white">Page not found</h2>
      <p className="mt-2 text-sm text-muted dark:text-slate-400">The page you requested does not exist.</p>
      <Link to="/" className="btn-primary mt-6">Back to Dashboard</Link>
    </div>
  )
}
