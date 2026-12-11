export function cn(...parts) {
  return parts.filter(Boolean).join(' ')
}

export function formatDate(value, withTime = true) {
  if (!value) return '-'
  const d = new Date(value)
  if (Number.isNaN(d.getTime())) return value
  return d.toLocaleString(undefined, withTime
    ? { year: 'numeric', month: 'short', day: '2-digit', hour: '2-digit', minute: '2-digit' }
    : { year: 'numeric', month: 'short', day: '2-digit' })
}

export function formatPercent(v) {
  if (v == null || Number.isNaN(Number(v))) return '-'
  return `${Math.round(Number(v))}%`
}

export function downloadBlob(blob, filename) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(url)
}

export function toCsv(rows, columns) {
  const escape = (val) => {
    const s = val == null ? '' : String(val)
    return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s
  }
  const header = columns.map((c) => escape(c.label)).join(',')
  const body = rows.map((r) => columns.map((c) => escape(typeof c.value === 'function' ? c.value(r) : r[c.key])).join(','))
  return [header, ...body].join('\n')
}

export function randomId() {
  return Math.random().toString(36).slice(2, 10)
}
export function resolveMediaUrl(path) {
  if (!path) return null
  if (/^(data:|https?:|blob:)/i.test(path)) return path
  const base = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'
  return `${base}${path.startsWith('/') ? '' : '/'}${path}`
}
