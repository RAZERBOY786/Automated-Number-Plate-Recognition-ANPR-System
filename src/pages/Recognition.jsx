import { useMemo, useState } from 'react'
import { ScanLine, CheckCircle2, Copy, Download, RotateCcw, Clock, Gauge, Calendar, Image as ImageIcon } from 'lucide-react'
import ImageUploader from '../components/common/ImageUploader'
import StatusBadge from '../components/common/StatusBadge'
import { useToast } from '../context/ToastContext'
import { recognizePlate } from '../services/recognitionService'
import { formatDate, formatPercent } from '../utils/helpers'

const STAGES = ['Uploading Image', 'Detecting Number Plate', 'Enhancing Image', 'Extracting Registration Number', 'Completing Recognition']

export default function Recognition() {
  const toast = useToast()
  const [file, setFile] = useState(null)
  const [preview, setPreview] = useState('')
  const [loading, setLoading] = useState(false)
  const [stageIndex, setStageIndex] = useState(-1)
  const [result, setResult] = useState(null)

  const onSelect = (f) => {
    if (preview?.startsWith('blob:')) URL.revokeObjectURL(preview)
    setFile(f)
    setPreview(URL.createObjectURL(f))
    setResult(null)
    setStageIndex(-1)
  }
  const onClear = () => {
    if (preview?.startsWith('blob:')) URL.revokeObjectURL(preview)
    setFile(null); setPreview(''); setResult(null); setStageIndex(-1)
  }

  const startRecognition = async () => {
    if (!file) { toast.error('Please upload a vehicle image first.'); return }
    setLoading(true)
    setResult(null)
    setStageIndex(0)
    try {
      const res = await recognizePlate(file, (stage) => {
        const idx = STAGES.indexOf(stage)
        setStageIndex(idx >= 0 ? idx : 0)
      })
      setStageIndex(STAGES.length - 1)
      setResult(res)
      toast[res.status === 'failed' ? 'error' : 'success'](res.status === 'failed' ? (res.error || 'No plate detected.') : 'Recognition completed.')
    } catch (e) {
      toast.error(e.message || 'Recognition failed. Make sure the backend is running.')
      setStageIndex(-1)
    } finally {
      setLoading(false)
    }
  }

  const copyPlate = async () => {
    if (!result?.plate) return
    try {
      await navigator.clipboard.writeText(result.plate)
      toast.success('Registration number copied.')
    } catch {
      toast.error('Could not copy to clipboard.')
    }
  }

  const downloadPlate = async () => {
    if (!result?.plateImage) return
    try {
      const res = await fetch(result.plateImage)
      const blob = await res.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `${result.plate || 'plate'}.png`
      a.click()
      URL.revokeObjectURL(url)
    } catch {
      window.open(result.plateImage, '_blank')
    }
  }

  const downloadResult = () => {
    if (!result) return
    const payload = { ...result, image: result.image?.startsWith('blob:') ? '[local preview]' : result.image }
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `${result.id}-result.json`
    a.click()
    URL.revokeObjectURL(url)
  }

  const progress = stageIndex >= 0 ? ((stageIndex + 1) / STAGES.length) * 100 : 0
  const bboxStyle = useMemo(() => {
    const b = result?.bbox
    if (!b || b.x1 == null || !result?._imgSize) return null
    const { w, h } = result._imgSize
    if (!w || !h) return null
    return { left: `${(b.x1 / w) * 100}%`, top: `${(b.y1 / h) * 100}%`, width: `${((b.x2 - b.x1) / w) * 100}%`, height: `${((b.y2 - b.y1) / h) * 100}%` }
  }, [result])

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-semibold text-navy dark:text-white">Number Plate Recognition</h2>
        <p className="mt-1 text-sm text-muted dark:text-slate-400">Upload a vehicle image to automatically detect and extract its registration number.</p>
      </div>

      <div className="grid gap-6 xl:grid-cols-5">
        <div className="xl:col-span-3 space-y-6">
          <div className="card p-5">
            <div className="mb-4">
              <h3 className="text-base font-semibold text-navy dark:text-white">Upload Vehicle Image</h3>
              <p className="text-sm text-muted dark:text-slate-400">Select a clear image showing the vehicle number plate.</p>
            </div>
            <ImageUploader file={file} preview={preview} onSelect={onSelect} onClear={onClear} />
            <div className="mt-5 flex flex-wrap items-center gap-3">
              <button className="btn-primary" onClick={startRecognition} disabled={!file || loading}>
                <ScanLine size={16} /> {loading ? 'Processing...' : 'Start Recognition'}
              </button>
              <button className="btn-secondary" onClick={onClear} disabled={loading}>Reset</button>
            </div>
          </div>

          {(loading || stageIndex >= 0) && (
            <div className="card p-5">
              <div className="flex items-center justify-between gap-4">
                <div>
                  <h3 className="text-base font-semibold text-navy dark:text-white">Recognition Progress</h3>
                  <p className="text-sm text-muted dark:text-slate-400">{loading ? 'Processing your image...' : 'Processing completed.'}</p>
                </div>
                <span className="text-sm font-medium text-brand">{Math.round(progress)}%</span>
              </div>
              <div className="mt-4 h-2.5 w-full rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                <div className="h-full rounded-full bg-brand transition-all duration-500" style={{ width: `${progress}%` }} />
              </div>
              <div className="mt-5 grid gap-3 sm:grid-cols-2">
                {STAGES.map((s, i) => {
                  const done = stageIndex > i || (!loading && stageIndex === i && result)
                  const active = loading && stageIndex === i
                  return (
                    <div key={s} className="flex items-center gap-3 text-sm">
                      <div className={`flex h-7 w-7 items-center justify-center rounded-full border ${done ? 'bg-green-50 border-green-200 text-green-600 dark:bg-green-950/30 dark:border-green-900' : active ? 'bg-blue-50 border-blue-200 text-brand dark:bg-blue-950/30 dark:border-blue-900' : 'bg-slate-50 border-slate-200 text-slate-400 dark:bg-slate-800 dark:border-slate-700'}`}>
                        {done ? <CheckCircle2 size={15} /> : <span className={`h-2 w-2 rounded-full ${active ? 'bg-brand animate-pulse' : 'bg-slate-300 dark:bg-slate-600'}`} />}
                      </div>
                      <span className={done ? 'text-slate-700 dark:text-slate-200' : active ? 'text-brand font-medium' : 'text-slate-400'}>{s}</span>
                    </div>
                  )
                })}
              </div>
            </div>
          )}
        </div>

        <div className="xl:col-span-2 space-y-6">
          <div className="card p-5">
            <h3 className="text-base font-semibold text-navy dark:text-white">Recognition Result</h3>
            <p className="text-sm text-muted dark:text-slate-400">Extracted plate details will appear here.</p>

            {!result ? (
              <div className="mt-6 flex flex-col items-center justify-center rounded-xl border border-dashed border-slate-200 dark:border-slate-800 py-14 text-center px-6">
                <div className="flex h-14 w-14 items-center justify-center rounded-full bg-slate-100 text-slate-400 dark:bg-slate-800"><ImageIcon size={26} /></div>
                <p className="mt-4 text-sm font-medium text-navy dark:text-slate-100">No result yet</p>
                <p className="mt-1 text-sm text-muted dark:text-slate-400">Upload an image and click "Start Recognition".</p>
              </div>
            ) : (
              <div className="mt-5 space-y-5">
                <div className="rounded-xl border border-line dark:border-slate-800 overflow-hidden bg-slate-50 dark:bg-slate-800/30">
                  <div className="relative inline-block w-full">
                    <img src={result.image} alt="Recognized vehicle" className="w-full max-h-64 object-contain bg-slate-100 dark:bg-slate-950/40" onLoad={(e) => { const el = e.currentTarget; setResult((r) => r ? { ...r, _imgSize: { w: el.naturalWidth, h: el.naturalHeight } } : r) }} />
                    {bboxStyle && (
                      <div className="absolute border-2 border-green-500 rounded-sm shadow-[0_0_0_2px_rgba(22,163,74,0.2)]" style={bboxStyle}>
                        <span className="absolute -top-6 left-0 rounded bg-green-600 px-1.5 py-0.5 text-[10px] font-semibold text-white">Plate Detected</span>
                      </div>
                    )}
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div className="rounded-lg bg-slate-50 dark:bg-slate-800/50 p-3">
                    <p className="text-xs text-muted dark:text-slate-400">Detected Plate Crop</p>
                    {result.plateImage ? <img src={result.plateImage} alt="Plate crop" className="mt-2 h-14 w-full rounded border border-line dark:border-slate-700 object-contain bg-white" /> : <p className="mt-3 text-sm text-muted">Not available</p>}
                  </div>
                  <div className="rounded-lg bg-slate-50 dark:bg-slate-800/50 p-3">
                    <p className="text-xs text-muted dark:text-slate-400">Detection Status</p>
                    <div className="mt-3"><StatusBadge status={result.status} /></div>
                  </div>
                </div>

                <div className="rounded-xl bg-navy px-4 py-4 text-white dark:bg-slate-800">
                  <p className="text-xs font-medium uppercase tracking-wider text-slate-300">Extracted Registration Number</p>
                  <p className="mt-2 font-mono text-2xl font-bold tracking-wider">{result.plate}</p>
                </div>

                {result.error && <p className="text-sm text-amber-700 dark:text-amber-300">{result.error}</p>}

                <div className="grid grid-cols-2 gap-3 text-sm">
                  <div className="flex items-center gap-2 text-slate-600 dark:text-slate-300"><Gauge size={16} className="text-brand" /><span>Confidence: <span className="font-medium text-navy dark:text-white">{formatPercent(result.confidence)}</span></span></div>
                  <div className="flex items-center gap-2 text-slate-600 dark:text-slate-300"><Clock size={16} className="text-brand" /><span>Time: <span className="font-medium text-navy dark:text-white">{result.processingTime}s</span></span></div>
                  <div className="flex items-center gap-2 text-slate-600 dark:text-slate-300 col-span-2"><Calendar size={16} className="text-brand" /><span>{formatDate(result.timestamp)}</span></div>
                </div>

                <div className="flex flex-wrap gap-2 pt-1">
                  <button className="btn-secondary py-2" onClick={copyPlate}><Copy size={15} /> Copy Number</button>
                  <button className="btn-secondary py-2" onClick={downloadPlate} disabled={!result.plateImage}><Download size={15} /> Plate</button>
                  <button className="btn-secondary py-2" onClick={downloadResult}><Download size={15} /> Result</button>
                  <button className="btn-primary py-2" onClick={onClear}><RotateCcw size={15} /> New Recognition</button>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
