import api from './api'
import { getHistory } from './historyService'

export async function getAnalytics() {
  const { data } = await api.get('/api/analytics')
  const daily = (data.daily || []).map((d) => ({
    day: formatDay(d.date || d.day),
    total: Number(d.total || 0),
    successful: Number(d.successful || 0),
    failed: Number(d.failed || 0),
    recognitions: Number(d.total || 0),
  }))

  let prefixes = data.prefixes || data.top_prefixes || []
  let confidenceBuckets = data.confidenceBuckets || data.confidence_distribution || []

  if ((!prefixes.length || !confidenceBuckets.length)) {
    try {
      const items = await getHistory()
      if (!prefixes.length) prefixes = computePrefixes(items)
      if (!confidenceBuckets.length) confidenceBuckets = computeBuckets(items)
    } catch {
      // ignore; charts will show empty states
    }
  } else {
    confidenceBuckets = confidenceBuckets.map((b) => ({ range: b.range || b.name, count: Number(b.count || 0) }))
  }

  return {
    total: Number(data.total_images_processed ?? data.total ?? 0),
    successful: Number(data.successful_recognitions ?? data.successful ?? 0),
    failed: Number(data.failed_recognitions ?? data.failed ?? 0),
    review: Number(data.review_required ?? 0),
    avgConfidence: toPct(data.average_ocr_confidence ?? data.avgConfidence),
    avgDetection: toPct(data.average_detection_confidence),
    daily,
    prefixes,
    confidenceBuckets,
    statusDistribution: data.status_distribution || [],
  }
}

function formatDay(value) {
  if (!value) return ''
  const d = new Date(value)
  if (Number.isNaN(d.getTime())) return String(value)
  return d.toLocaleDateString(undefined, { month: 'short', day: '2-digit' })
}

function toPct(v) {
  const n = Number(v)
  if (!Number.isFinite(n)) return 0
  return n <= 1 ? Number((n * 100).toFixed(1)) : Number(n.toFixed(1))
}

function computePrefixes(items) {
  const map = {}
  items.filter((i) => i.status === 'successful').forEach((i) => {
    const p = (i.plate || '').slice(0, 2).toUpperCase()
    if (!p || p === 'UN' || p === 'NO') return
    map[p] = (map[p] || 0) + 1
  })
  return Object.entries(map).map(([prefix, count]) => ({ prefix, count })).sort((a, b) => b.count - a.count).slice(0, 6)
}

function computeBuckets(items) {
  return [
    { range: '90-100%', count: items.filter((i) => i.confidence >= 90).length },
    { range: '80-89%', count: items.filter((i) => i.confidence >= 80 && i.confidence < 90).length },
    { range: '70-79%', count: items.filter((i) => i.confidence >= 70 && i.confidence < 80).length },
    { range: '<70%', count: items.filter((i) => i.confidence > 0 && i.confidence < 70).length },
  ].filter((b) => b.count > 0 || true)
}
