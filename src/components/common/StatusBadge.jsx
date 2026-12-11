const styles = {
  successful: 'bg-green-50 text-green-700 ring-green-600/20 dark:bg-green-950/30 dark:text-green-400',
  review: 'bg-amber-50 text-amber-700 ring-amber-600/20 dark:bg-amber-950/30 dark:text-amber-400',
  failed: 'bg-red-50 text-red-700 ring-red-600/20 dark:bg-red-950/30 dark:text-red-400',
  processing: 'bg-blue-50 text-blue-700 ring-blue-600/20 dark:bg-blue-950/30 dark:text-blue-400',
  default: 'bg-slate-100 text-slate-700 ring-slate-600/20 dark:bg-slate-800 dark:text-slate-300',
}

export default function StatusBadge({ status }) {
  const key = (status || '').toLowerCase()
  const cls = styles[key] || styles.default
  const labels = { successful: 'Successful', review: 'Review', failed: 'Failed', processing: 'Processing' }
  const label = labels[key] || (key ? key.charAt(0).toUpperCase() + key.slice(1) : 'Unknown')
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-1 text-xs font-medium ring-1 ring-inset ${cls}`}>
      {label}
    </span>
  )
}
