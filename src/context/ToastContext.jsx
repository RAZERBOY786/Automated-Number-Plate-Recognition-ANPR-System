import { createContext, useCallback, useContext, useMemo, useState } from 'react'
import { CheckCircle2, AlertCircle, Info, X } from 'lucide-react'
import { randomId } from '../utils/helpers'

const ToastContext = createContext(null)

const icons = {
  success: CheckCircle2,
  error: AlertCircle,
  info: Info,
}

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([])

  const remove = useCallback((id) => setToasts((t) => t.filter((x) => x.id !== id)), [])
  const push = useCallback((toast) => {
    const id = randomId()
    const item = { id, type: 'info', duration: 3200, ...toast }
    setToasts((t) => [...t, item])
    if (item.duration) setTimeout(() => remove(id), item.duration)
  }, [remove])

  const value = useMemo(() => ({
    push,
    success: (message, opts={}) => push({ type: 'success', message, ...opts }),
    error: (message, opts={}) => push({ type: 'error', message, ...opts }),
    info: (message, opts={}) => push({ type: 'info', message, ...opts }),
  }), [push])

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div className="fixed top-4 right-4 z-[100] flex w-[360px] max-w-[calc(100vw-2rem)] flex-col gap-2">
        {toasts.map((t) => {
          const Icon = icons[t.type] || Info
          const tone = t.type === 'success' ? 'text-green-600 bg-green-50 border-green-200 dark:bg-green-950/30 dark:border-green-900'
            : t.type === 'error' ? 'text-red-600 bg-red-50 border-red-200 dark:bg-red-950/30 dark:border-red-900'
            : 'text-blue-600 bg-blue-50 border-blue-200 dark:bg-blue-950/30 dark:border-blue-900'
          return (
            <div key={t.id} className={`pointer-events-auto flex items-start gap-3 rounded-lg border px-4 py-3 shadow-lg ${tone}`}>
              <Icon size={18} className="mt-0.5 shrink-0" />
              <p className="text-sm text-slate-700 dark:text-slate-200 flex-1">{t.message}</p>
              <button onClick={() => remove(t.id)} className="text-slate-400 hover:text-slate-700 dark:hover:text-slate-200">
                <X size={16} />
              </button>
            </div>
          )
        })}
      </div>
    </ToastContext.Provider>
  )
}

export function useToast() {
  const ctx = useContext(ToastContext)
  if (!ctx) throw new Error('useToast must be used within ToastProvider')
  return ctx
}
