import api from './api'
import { normalizeRecognition } from './recognitionService'

export async function getHistory() {
  const { data } = await api.get('/api/history')
  const list = Array.isArray(data) ? data : (data.items || data.results || [])
  return list.map(normalizeRecognition)
}

export async function getHistoryById(id) {
  const { data } = await api.get(`/api/history/${id}`)
  return normalizeRecognition(data)
}

export async function deleteHistory(id) {
  await api.delete(`/api/history/${id}`)
  return { ok: true }
}

export async function clearHistory() {
  const items = await getHistory()
  await Promise.all(items.map((item) => api.delete(`/api/history/${item.id}`)))
  return { ok: true, deleted: items.length }
}
