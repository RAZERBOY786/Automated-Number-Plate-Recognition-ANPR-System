import { TrendingUp, TrendingDown, Minus } from 'lucide-react'

export default function StatCard({ title, value, icon: Icon, change, changeLabel = 'vs last period', tone = 'blue' }) {
  const tones = {
    blue: 'bg-blue-50 text-brand dark:bg-blue-950/30',
    green: 'bg-green-50 text-green-600 dark:bg-green-950/30',
    amber: 'bg-amber-50 text-amber-600 dark:bg-amber-950/30',
    red: 'bg-red-50 text-red-600 dark:bg-red-950/30',
  }
  const up = typeof change === 'number' && change > 0
  const down = typeof change === 'number' && change < 0
  return (
    <div className="card p-5">
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="text-sm font-medium text-muted dark:text-slate-400">{title}</p>
          <p className="mt-2 text-3xl font-semibold tracking-tight text-navy dark:text-white">{value}</p>
        </div>
        {Icon && (
          <div className={`flex h-11 w-11 items-center justify-center rounded-lg ${tones[tone] || tones.blue}`}>
            <Icon size={22} />
          </div>
        )}
      </div>
      {change !== undefined && (
        <div className="mt-4 flex items-center gap-2 text-xs">
          <span className={`inline-flex items-center gap-1 font-medium ${up ? 'text-green-600' : down ? 'text-red-600' : 'text-slate-500'}`}>
            {up ? <TrendingUp size={14} /> : down ? <TrendingDown size={14} /> : <Minus size={14} />}
            {up ? '+' : ''}{change}%
          </span>
          <span className="text-muted dark:text-slate-400">{changeLabel}</span>
        </div>
      )}
    </div>
  )
}
