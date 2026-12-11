import { useRef, useState } from 'react'
import { UploadCloud, Image as ImageIcon, X, RefreshCw } from 'lucide-react'
import { MAX_UPLOAD_SIZE, ACCEPTED_IMAGE_TYPES, ACCEPTED_EXTENSIONS } from '../../utils/constants'

export default function ImageUploader({ file, preview, onSelect, onClear }) {
  const inputRef = useRef(null)
  const [dragOver, setDragOver] = useState(false)
  const [error, setError] = useState('')

  const validate = (f) => {
    if (!f) return 'No file selected.'
    if (!ACCEPTED_IMAGE_TYPES.includes(f.type)) return 'Unsupported format. Use JPG, PNG, or WEBP.'
    if (f.size > MAX_UPLOAD_SIZE) return 'File is too large. Maximum size is 10 MB.'
    return ''
  }

  const handleFile = (f) => {
    const err = validate(f)
    if (err) { setError(err); return }
    setError('')
    onSelect(f)
  }

  const onDrop = (e) => {
    e.preventDefault()
    setDragOver(false)
    const f = e.dataTransfer.files?.[0]
    if (f) handleFile(f)
  }

  return (
    <div className="space-y-3">
      {!preview ? (
        <div
          onDragOver={(e) => { e.preventDefault(); setDragOver(true) }}
          onDragLeave={() => setDragOver(false)}
          onDrop={onDrop}
          onClick={() => inputRef.current?.click()}
          className={`relative flex min-h-[320px] cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-10 text-center transition-colors ${dragOver ? 'border-brand bg-blue-50/60 dark:bg-blue-950/20' : 'border-slate-300 bg-slate-50/50 hover:border-brand hover:bg-blue-50/30 dark:border-slate-700 dark:bg-slate-800/30'}`}
        >
          <input ref={inputRef} type="file" accept={ACCEPTED_EXTENSIONS.join(',')} className="hidden" onChange={(e) => handleFile(e.target.files?.[0])} />
          <div className="flex h-14 w-14 items-center justify-center rounded-full bg-blue-100 text-brand dark:bg-blue-950/40">
            <UploadCloud size={28} />
          </div>
          <p className="mt-4 text-base font-medium text-navy dark:text-slate-100">Drag & drop a vehicle image here</p>
          <p className="mt-1 text-sm text-muted dark:text-slate-400">or click to browse from your computer</p>
          <p className="mt-4 text-xs text-slate-400">Supported: JPG, JPEG, PNG, WEBP · Max size: 10 MB</p>
        </div>
      ) : (
        <div className="rounded-xl border border-line dark:border-slate-800 overflow-hidden bg-slate-50 dark:bg-slate-800/30">
          <div className="relative flex items-center justify-center bg-slate-100 dark:bg-slate-950/40 min-h-[320px] p-4">
            <img src={preview} alt="Vehicle preview" className="max-h-[420px] w-auto max-w-full rounded-lg object-contain" />
          </div>
          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-line dark:border-slate-800 px-4 py-3 bg-white dark:bg-slate-900">
            <div className="flex items-center gap-3 min-w-0">
              <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-blue-50 text-brand dark:bg-blue-950/30"><ImageIcon size={18} /></div>
              <div className="min-w-0">
                <p className="text-sm font-medium text-navy dark:text-slate-100 truncate">{file?.name}</p>
                <p className="text-xs text-muted">{file ? (file.size / 1024 / 1024).toFixed(2) + ' MB' : ''}</p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <button type="button" className="btn-secondary py-2" onClick={() => inputRef.current?.click()}><RefreshCw size={16} /> Replace</button>
              <button type="button" className="btn-secondary py-2 text-red-600 hover:text-red-700 hover:bg-red-50 dark:hover:bg-red-950/20" onClick={onClear}><X size={16} /> Remove</button>
              <input ref={inputRef} type="file" accept={ACCEPTED_EXTENSIONS.join(',')} className="hidden" onChange={(e) => handleFile(e.target.files?.[0])} />
            </div>
          </div>
        </div>
      )}
      {error && <p className="text-sm text-red-600">{error}</p>}
    </div>
  )
}
