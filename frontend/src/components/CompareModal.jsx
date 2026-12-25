import { useEffect } from 'react'
import { Chip, Score } from './ui.jsx'

export default function CompareModal({ candidates, job, onClose }) {
  useEffect(() => {
    const onKey = (e) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  const sets = candidates.map((c) => new Set(c.skills || []))
  const common = [...sets[0]].filter((s) => sets.every((x) => x.has(s)))
  const cols = `10rem repeat(${candidates.length}, minmax(0, 1fr))`
  const Row = ({ label, children }) => (
    <div className="grid items-start gap-4 border-t border-line py-3" style={{ gridTemplateColumns: cols }}>
      <div className="text-sm font-medium text-soft">{label}</div>{children}
    </div>
  )

  return (
    <div className="fixed inset-0 z-30 flex items-center justify-center bg-ink/40 p-4" onClick={onClose}>
      <div role="dialog" aria-label="Compare candidates" onClick={(e) => e.stopPropagation()}
        className="max-h-[90vh] w-full max-w-4xl overflow-auto rounded-lg bg-surface p-6 shadow-xl">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="font-display text-2xl font-bold">Compare candidates</h2>
          <button onClick={onClose} className="text-sm font-semibold text-soft hover:text-ink">Close</button>
        </div>
        <div className="grid gap-4 pb-3" style={{ gridTemplateColumns: cols }}>
          <div />
          {candidates.map((c) => (
            <div key={c.resumeId}>
              <div className="font-semibold">{c.name}</div>
              <Score value={c.matchScore} size="lg" />
              <div className="text-xs text-soft">{job ? `match for ${job.title}` : 'profile score'}</div>
            </div>
          ))}
        </div>
        <Row label="Experience">{candidates.map((c) => <div key={c.resumeId} className="text-sm">{Number(c.experienceYears)} yrs ({c.level})</div>)}</Row>
        <Row label="Education">{candidates.map((c) => <div key={c.resumeId} className="text-sm">{c.education}</div>)}</Row>
        <Row label="Skills found">{candidates.map((c) => <div key={c.resumeId} className="text-sm tabular-nums">{(c.skills || []).length}</div>)}</Row>
        {job && (
          <Row label="Missing required">
            {candidates.map((c) => (
              <div key={c.resumeId} className="flex flex-wrap gap-1">
                {c.missing.length ? c.missing.map((s) => <Chip key={s} tone="miss">{s}</Chip>) : <span className="text-sm text-match">None</span>}
              </div>
            ))}
          </Row>
        )}
        <Row label="In common">
          <div className="flex flex-wrap gap-1" style={{ gridColumn: `span ${candidates.length}` }}>
            {common.length ? common.map((s) => <Chip key={s} tone="match">{s}</Chip>) : <span className="text-sm text-soft">Nothing shared</span>}
          </div>
        </Row>
        <Row label="Only this candidate">
          {candidates.map((c, i) => {
            const others = sets.filter((_, j) => j !== i)
            const unique = (c.skills || []).filter((s) => others.every((o) => !o.has(s)))
            return (
              <div key={c.resumeId} className="flex flex-wrap gap-1">
                {unique.length ? unique.map((s) => <Chip key={s} tone="brand">{s}</Chip>) : <span className="text-sm text-soft">None</span>}
              </div>
            )
          })}
        </Row>
      </div>
    </div>
  )
}
