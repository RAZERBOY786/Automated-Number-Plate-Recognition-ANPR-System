import api from './api'
import { resolveMediaUrl } from '../utils/helpers'

export async function recognizePlate(file, onStage) {
  const form = new FormData()
  form.append('file', file)
  onStage?.('Uploading Image', 1, 5)
  const { data } = await api.post('/api/recognize', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  onStage?.('Completing Recognition', 5, 5)
  return normalizeRecognitionResponse(data, file)
}

export async function saveRecognition() {
  return { ok: true }
}

export function normalizeRecognition(d = {}) {
  const status = normalizeStatus(d.status, d.is_valid)
  return {
    id: d.id ?? d.record_id ?? `REC-${Date.now()}`,
    plate: d.registration_number || d.plate || d.number_plate || (status === 'failed' ? 'UNREADABLE' : 'UNKNOWN'),
    timestamp: d.created_at || d.timestamp || new Date().toISOString(),
    confidence: roundPct(d.ocr_confidence ?? d.confidence),
    detectionConfidence: roundPct(d.detection_confidence),
    processingTime: roundNum(d.processing_time ?? d.processingTime),
    status,
    image: resolveMediaUrl(d.original_image_path || d.original_image || d.image_url || d.image),
    plateImage: resolveMediaUrl(d.plate_image_path || d.plate_image || d.cropped_plate),
    bbox: normalizeBbox(d.bounding_box || d.bbox),
    source: d.source_type || d.source || 'api',
    error: d.validation_message || d.error || d.message || null,
    rawText: d.raw_ocr_text || d.raw_text || '',
  }
}

export function normalizeRecognitionResponse(data = {}, file) {
  const first = Array.isArray(data.results) && data.results.length ? data.results[0] : null
  const original = resolveMediaUrl(data.original_image) || (file ? URL.createObjectURL(file) : null)
  if (!first) {
    return {
      id: data.image_group_id || `REC-${Date.now()}`,
      plate: 'NO PLATE DETECTED',
      timestamp: new Date().toISOString(),
      confidence: 0,
      detectionConfidence: 0,
      processingTime: roundNum(data.processing_time),
      status: 'failed',
      image: original,
      plateImage: null,
      bbox: null,
      source: 'api',
      error: data.message || 'No number plate detected in the image.',
      rawText: '',
      totalPlates: 0,
      allResults: [],
    }
  }
  return {
    id: data.image_group_id || `REC-${Date.now()}`,
    plate: first.registration_number || first.raw_text || 'UNREADABLE',
    timestamp: new Date().toISOString(),
    confidence: roundPct(first.ocr_confidence),
    detectionConfidence: roundPct(first.detection_confidence),
    processingTime: roundNum(first.processing_time ?? data.processing_time),
    status: normalizeStatus(first.status, first.is_valid),
    image: resolveMediaUrl(first.original_image) || original,
    plateImage: resolveMediaUrl(first.plate_image),
    bbox: normalizeBbox(first.bounding_box),
    source: 'api',
    error: first.validation_message || null,
    rawText: first.raw_text || '',
    totalPlates: data.total_plates_detected || data.results.length,
    allResults: (data.results || []).map((r) => ({
      plate: r.registration_number || r.raw_text || 'UNREADABLE',
      confidence: roundPct(r.ocr_confidence),
      status: normalizeStatus(r.status, r.is_valid),
      bbox: normalizeBbox(r.bounding_box),
      plateImage: resolveMediaUrl(r.plate_image),
    })),
  }
}

function normalizeStatus(status, isValid) {
  const s = (status || '').toLowerCase()
  if (s === 'success' || s === 'successful') return 'successful'
  if (s === 'review') return 'review'
  if (s === 'failed' || s === 'no_plate' || s === 'error') return 'failed'
  if (typeof isValid === 'boolean') return isValid ? 'successful' : 'review'
  return 'failed'
}

function normalizeBbox(b) {
  if (!b) return null
  const x1 = num(b.x1 ?? b.x)
  const y1 = num(b.y1 ?? b.y)
  const x2 = num(b.x2 ?? (b.w != null && b.x != null ? b.x + b.w : null))
  const y2 = num(b.y2 ?? (b.h != null && b.y != null ? b.y + b.h : null))
  if ([x1, y1, x2, y2].every((v) => v != null)) return { x1, y1, x2, y2 }
  return null
}

function num(v) { const n = Number(v); return Number.isFinite(n) ? n : null }
function roundNum(v) { const n = Number(v); return Number.isFinite(n) ? Number(n.toFixed(2)) : 0 }
function roundPct(v) {
  const n = Number(v)
  if (!Number.isFinite(n)) return 0
  return n <= 1 ? Number((n * 100).toFixed(1)) : Number(n.toFixed(1))
}
