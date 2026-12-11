import { useEffect, useMemo, useState } from 'react'
import { BarChart3, CheckCircle2, XCircle, Gauge } from 'lucide-react'
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell, Legend } from 'recharts'
import StatCard from '../components/common/StatCard'
import LoadingSpinner from '../components/common/LoadingSpinner'
import { getAnalytics } from '../services/analyticsService'
import { formatPercent } from '../utils/helpers'

const COLORS = ['#2563EB', '#DC2626', '#F59E0B', '#94A3B8']

export default function Analytics() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [range, setRange] = useState('30')
  const [error, setError] = useState('')

  const load = async () => {
    setLoading(true)
    setError('')
    try {
      setData(await getAnalytics())
    } catch (e) {
      setError(e.message || 'Failed to load analytics.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  const filteredDaily = useMemo(() => {
    if (!data?.daily) return []
    const n = range === '7' ? 7 : range === '90' ? 90 : 30
    return data.daily.slice(-n)
  }, [data, range])

  if (loading) return <LoadingSpinner label="Loading analytics..." />
  const d = data || { total: 0, successful: 0, failed: 0, avgConfidence: 0, daily: [], confidenceBuckets: [] }
  const successRate = d.total ? ((d.successful / d.total) * 100).toFixed(1) : 0
  const noData = d.total === 0

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h2 className="text-2xl font-semibold text-navy dark:text-white">Analytics</h2>
          <p className="mt-1 text-sm text-muted dark:text-slate-400">Insights into recognition performance and plate detection trends.</p>
        </div>
        <div className="flex items-center gap-2">
          <label className="text-sm text-muted dark:text-slate-400">Range</label>
          <select className="input w-auto" value={range} onChange={(e) => setRange(e.target.value)}>
            <option value="7">Last 7 days</option>
            <option value="30">Last 30 days</option>
            <option value="90">Last 90 days</option>
          </select>
          <button className="btn-secondary" onClick={load}>Refresh</button>
        </div>
      </div>

      {error && <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700 dark:bg-red-950/20 dark:border-red-900 dark:text-red-300">{error}</div>}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard title="Total Recognitions" value={d.total} icon={BarChart3} tone="blue" />
        <StatCard title="Successful Recognition Rate" value={`${successRate}%`} icon={CheckCircle2} tone="green" />
        <StatCard title="Failed / Review" value={d.failed} icon={XCircle} tone="red" />
        <StatCard title="Average OCR Confidence" value={formatPercent(d.avgConfidence)} icon={Gauge} tone="amber" />
      </div>

      <div className="grid gap-6 xl:grid-cols-3">
        <div className="card p-5 xl:col-span-2">
          <div className="mb-5">
            <h3 className="text-base font-semibold text-navy dark:text-white">Daily Recognition Trends</h3>
            <p className="text-sm text-muted dark:text-slate-400">Recognition volume and outcomes over time</p>
          </div>
          <div className="h-80">
            {filteredDaily.length === 0 ? <div className="h-full flex items-center justify-center text-sm text-muted">No trend data available.</div> : (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={filteredDaily} margin={{ top: 5, right: 10, left: -10, bottom: 0 }}>
                  <defs>
                    <linearGradient id="gSuccess" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#2563EB" stopOpacity={0.2} /><stop offset="95%" stopColor="#2563EB" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
                  <XAxis dataKey="day" tick={{ fontSize: 12, fill: '#64748B' }} axisLine={false} tickLine={false} />
                  <YAxis tick={{ fontSize: 12, fill: '#64748B' }} axisLine={false} tickLine={false} allowDecimals={false} />
                  <Tooltip contentStyle={{ borderRadius: 10, border: '1px solid #E2E8F0' }} />
                  <Legend />
                  <Area type="monotone" dataKey="successful" name="Successful" stroke="#2563EB" fill="url(#gSuccess)" strokeWidth={2} />
                  <Area type="monotone" dataKey="failed" name="Failed/Review" stroke="#EF4444" fill="transparent" strokeWidth={2} />
                </AreaChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>

        <div className="card p-5">
          <div className="mb-5">
            <h3 className="text-base font-semibold text-navy dark:text-white">Confidence Distribution</h3>
            <p className="text-sm text-muted dark:text-slate-400">OCR confidence score ranges</p>
          </div>
          <div className="h-64">
            {noData || !d.confidenceBuckets?.length ? <div className="h-full flex items-center justify-center text-sm text-muted">No confidence data available.</div> : (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={d.confidenceBuckets} dataKey="count" nameKey="range" innerRadius={55} outerRadius={85} paddingAngle={3}>
                    {d.confidenceBuckets.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            )}
          </div>
          <div className="space-y-2.5">
            {(d.confidenceBuckets || []).map((b, i) => (
              <div key={b.range} className="flex items-center justify-between text-sm">
                <div className="flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-full" style={{ background: COLORS[i % COLORS.length] }} /><span className="text-slate-600 dark:text-slate-300">{b.range}</span></div>
                <span className="font-medium text-navy dark:text-white">{b.count}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
