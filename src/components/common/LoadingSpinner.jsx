export default function LoadingSpinner({ label = 'Loading...', size = 20, className = '' }) {
  const px = typeof size === 'number' ? `${size}px` : size
  return (
    <div className={`inline-flex items-center gap-3 text-sm text-slate-600 dark:text-slate-300 ${className}`}>
      <span
        className="inline-block animate-spin rounded-full border-2 border-slate-200 border-t-brand"
        style={{ width: px, height: px }}
        aria-hidden="true"
      />
      {label && <span>{label}</span>}
    </div>
  )
}
