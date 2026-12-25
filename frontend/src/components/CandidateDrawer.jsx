import { useEffect, useState } from 'react'
import { api } from '../api.js'
import { Button, Chip, ErrorNote, Score, Spinner } from './ui.jsx'

export default function CandidateDrawer({ id, onClose, onDeleted }) {
  const [r, setR] = useState(null)
  const [error, setError] = useState('')
  const [confirming, setConfirming] = useState(false)

  useEffect(() => { api.resume(id).then(setR).catch((e) => setError(e.message)) }, [id])
  useEffect(() => {
    const onKey = (e) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  async function download() {
    try { window.open((await api.downloadUrl(id)).url, '_blank', 'noopener') } catch (e) { setError(e.message) }
  }
  async function remove() {
    try { await api.deleteResume(id); onDeleted() } catch (e) { setError(e.message) }
  }
  async function toggleShortlist() {
    try {
      const result = await api.shortlistResume(id, !r.shortlisted)
      setR((current) => ({ ...current, shortlisted: result.shortlisted }))
    } catch (e) {
      setError(e.message)
    }
  }

  return (
    <div className="fixed inset-0 z-30 flex justify-end bg-ink/30" onClick={onClose}>
      <aside role="dialog" aria-label="Candidate details" onClick={(e) => e.stopPropagation()}
        className="slide-in flex h-full w-full max-w-lg flex-col overflow-y-auto bg-surface shadow-xl">
        <div className="flex items-center justify-between border-b border-line px-5 py-3">
          <h2 className="font-display text-lg font-bold">Candidate</h2>
          <button onClick={onClose} className="text-sm font-semibold text-soft hover:text-ink">Close</button>
        </div>
        <div className="space-y-6 p-5">
          <ErrorNote>{error}</ErrorNote>
          {!r && !error && <div className="flex items-center gap-2 text-soft"><Spinner /> Loading</div>}
          {r && (
            <>
              <div className="flex items-start justify-between gap-4">
                <div>
                  <h3 className="font-display text-2xl font-bold">{r.name}</h3>
                  <p className="text-sm text-soft">{r.email}{r.phone && ` · ${r.phone}`}</p>
                  <p className="mt-1 text-sm">{r.level} · {Number(r.experienceYears)} yrs · {r.education}</p>
                </div>
                <div className="text-right"><Score value={r.score} size="lg" /><div className="text-xs text-soft">profile score</div></div>
              </div>
              <section>
                <h4 className="font-display font-bold">Insights</h4>
                <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">{(r.insights || []).map((i) => <li key={i}>{i}</li>)}</ul>
              </section>
              <section>
                <h4 className="font-display font-bold">Skills ({(r.skills || []).length})</h4>
                <div className="mt-2 flex flex-wrap gap-1.5">{(r.skills || []).map((s) => <Chip key={s} tone="brand">{s}</Chip>)}</div>
              </section>
              <section>
                <h4 className="font-display font-bold">Certifications</h4>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {(r.certifications || []).length ? r.certifications.map((v) => <Chip key={v}>{v}</Chip>) : <span className="text-sm text-soft">None detected</span>}
                </div>
              </section>
              <section>
                <h4 className="font-display font-bold">Projects</h4>
                <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">
                  {(r.projects || []).length ? r.projects.map((v) => <li key={v}>{v}</li>) : <li className="text-soft">None detected</li>}
                </ul>
              </section>
              {(r.strengths || r.weaknesses || r.improvementSuggestions) && (
                <section>
                  <h4 className="font-display font-bold">AI analysis</h4>
                  <p className="mt-1 text-xs text-soft">
                    Source: {r.analysisSource === 'gemini' ? `Gemini (${r.analysisModel || 'configured model'})` : 'Deterministic fallback'}
                  </p>
                  {r.weaknesses?.length > 0 && <p className="mt-2 text-sm"><strong>Weaknesses:</strong> {r.weaknesses.join('; ')}</p>}
                  {r.improvementSuggestions?.length > 0 && <p className="mt-2 text-sm"><strong>Suggestions:</strong> {r.improvementSuggestions.join('; ')}</p>}
                </section>
              )}
              <section>
                <h4 className="font-display font-bold">Extracted text</h4>
                <pre className="mt-2 max-h-64 overflow-auto whitespace-pre-wrap rounded-md bg-paper p-3 text-xs leading-relaxed">{r.textPreview}</pre>
              </section>
              <div className="flex gap-2 border-t border-line pt-4">
                <Button variant="ghost" onClick={download}>Download original</Button>
                <Button variant={r.shortlisted ? 'danger' : 'ghost'} onClick={toggleShortlist}>
                  {r.shortlisted ? 'Remove shortlist' : 'Shortlist'}
                </Button>
                {confirming ? (
                  <>
                    <Button variant="danger" onClick={remove}>Confirm delete</Button>
                    <Button variant="ghost" onClick={() => setConfirming(false)}>Cancel</Button>
                  </>
                ) : <Button variant="danger" onClick={() => setConfirming(true)}>Delete</Button>}
              </div>
            </>
          )}
        </div>
      </aside>
    </div>
  )
}
