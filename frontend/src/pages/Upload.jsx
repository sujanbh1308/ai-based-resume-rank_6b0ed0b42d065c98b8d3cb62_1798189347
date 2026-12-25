import { useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, uploadToS3 } from '../api.js'
import { Spinner } from '../components/ui.jsx'

const MAX = 5 * 1024 * 1024
const OK_EXT = ['pdf', 'docx']
const MIME_BY_EXT = {
  pdf: 'application/pdf',
  docx: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

const LABEL = {
  queued: 'Waiting', uploading: 'Uploading', processing: 'Analyzing', done: 'Done', failed: 'Failed',
}

export default function Upload() {
  const [items, setItems] = useState([])
  const [dragging, setDragging] = useState(false)
  const input = useRef(null)

  const patch = (id, p) => setItems((all) => all.map((i) => (i.id === id ? { ...i, ...p } : i)))

  async function run(item) {
    try {
      patch(item.id, { state: 'uploading', progress: 0 })
      const ext = item.file.name.split('.').pop().toLowerCase()
      const { resumeId, upload } = await api.requestUpload({
        filename: item.file.name,
        contentType: MIME_BY_EXT[ext],
        fileSize: item.file.size,
      })
      await uploadToS3(upload, item.file, (progress) => patch(item.id, { progress }))
      patch(item.id, { state: 'processing', progress: 100 })
      for (let i = 0; i < 40; i++) {
        await sleep(1500)
        const r = await api.resume(resumeId)
        if (r.status === 'PROCESSED') return patch(item.id, { state: 'done', name: r.name, score: r.score })
        if (r.status === 'FAILED') return patch(item.id, { state: 'failed', error: r.errorMessage })
      }
      patch(item.id, { state: 'failed', error: 'Analysis is taking longer than expected. Check the dashboard later.' })
    } catch (e) {
      patch(item.id, { state: 'failed', error: e.message })
    }
  }

  function addFiles(fileList) {
    const added = [...fileList].map((file) => {
      const ext = file.name.split('.').pop().toLowerCase()
      let error = ''
      if (!OK_EXT.includes(ext)) error = 'Only PDF and DOCX files are supported.'
      else if (file.type && file.type !== MIME_BY_EXT[ext]) error = 'The selected file MIME type is not valid.'
      else if (file.size > MAX) error = 'File is larger than 5 MB.'
      else if (file.size === 0) error = 'File is empty.'
      return { id: crypto.randomUUID(), file, state: error ? 'failed' : 'queued', progress: 0, error }
    })
    setItems((all) => [...added, ...all])
    added.filter((i) => i.state === 'queued').forEach(run)
  }

  const finished = items.filter((i) => i.state === 'done').length

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-3xl font-bold">Upload resumes</h1>
        <p className="mt-1 text-soft">PDF or DOCX, up to 5 MB each. Files go straight to secure storage.</p>
      </div>

      <div onDragOver={(e) => { e.preventDefault(); setDragging(true) }} onDragLeave={() => setDragging(false)}
        onDrop={(e) => { e.preventDefault(); setDragging(false); addFiles(e.dataTransfer.files) }}
        className={`rounded-lg border-2 border-dashed p-12 text-center transition-colors ${dragging ? 'border-brand bg-brand-tint' : 'border-line bg-surface'}`}>
        <p className="font-display text-xl font-bold">Drop resumes here</p>
        <p className="mt-1 text-sm text-soft">or</p>
        <button onClick={() => input.current.click()}
          className="mt-3 rounded-md bg-brand px-4 py-2 text-sm font-semibold text-white hover:bg-brand-dark">
          Choose files
        </button>
        <input ref={input} type="file" multiple accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document" className="sr-only" aria-label="Choose resume files"
          onChange={(e) => { addFiles(e.target.files); e.target.value = '' }} />
      </div>

      {items.length > 0 && (
        <section aria-live="polite">
          <div className="mb-2 flex items-center justify-between">
            <h2 className="font-display text-xl font-bold">This session</h2>
            {finished > 0 && <Link to="/candidates" className="text-sm font-semibold text-brand hover:text-brand-dark">See ranked candidates</Link>}
          </div>
          <ul className="divide-y divide-line rounded-lg border border-line bg-surface">
            {items.map((i) => (
              <li key={i.id} className="flex items-center gap-4 px-4 py-3 text-sm">
                <div className="min-w-0 flex-1">
                  <div className="truncate font-medium">{i.file.name}</div>
                  {i.state === 'uploading' && (
                    <div className="mt-1.5 h-1.5 rounded bg-line"><div className="h-full rounded bg-brand" style={{ width: `${i.progress}%` }} /></div>
                  )}
                  {i.state === 'failed' && <div className="text-xs text-miss">{i.error}</div>}
                  {i.state === 'done' && <div className="text-xs text-soft">{i.name} · profile score {Math.round(i.score)}</div>}
                </div>
                <span className={`flex items-center gap-1.5 text-xs font-semibold ${
                  i.state === 'done' ? 'text-match' : i.state === 'failed' ? 'text-miss' : 'text-soft'}`}>
                  {(i.state === 'uploading' || i.state === 'processing') && <Spinner className="size-3.5" />}
                  {LABEL[i.state]}
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  )
}
