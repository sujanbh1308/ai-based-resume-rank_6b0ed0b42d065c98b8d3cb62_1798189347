import { useEffect, useMemo, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api } from '../api.js'
import { Button, Chip, ErrorNote, MatchTicks, Score, Spinner, field } from '../components/ui.jsx'
import CandidateDrawer from '../components/CandidateDrawer.jsx'
import CompareModal from '../components/CompareModal.jsx'

export default function Candidates() {
  const [params, setParams] = useSearchParams()
  const [jobs, setJobs] = useState([])
  const [jobId, setJobId] = useState(params.get('job') || '')
  const [minScore, setMinScore] = useState(0)
  const [minExp, setMinExp] = useState('')
  const [skills, setSkills] = useState('')
  const [education, setEducation] = useState('')
  const [search, setSearch] = useState('')
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [picked, setPicked] = useState([])
  const [openId, setOpenId] = useState(null)
  const [comparing, setComparing] = useState(false)
  const [reload, setReload] = useState(0)

  useEffect(() => { api.jobs().then((r) => setJobs(r.jobs)).catch(() => {}) }, [])

  useEffect(() => {
    let alive = true
    setLoading(true)
    const t = setTimeout(() => {
      const q = {}
      if (jobId) q.jobId = jobId
      if (minScore) q.minScore = minScore
      if (minExp) q.minExperience = minExp
      if (skills.trim()) q.skills = skills
      if (education.trim()) q.education = education
      if (search.trim()) q.search = search
      api.rank(q)
        .then((r) => { if (alive) { setData(r); setError('') } })
        .catch((e) => alive && setError(e.message))
        .finally(() => alive && setLoading(false))
    }, 300)
    return () => { alive = false; clearTimeout(t) }
  }, [jobId, minScore, minExp, skills, education, search, reload])

  function chooseJob(id) {
    setJobId(id)
    setParams(id ? { job: id } : {})
  }

  const rows = useMemo(() => {
    const term = search.trim().toLowerCase()
    return (data?.candidates || []).filter((c) =>
      !term || [c.name, c.email, ...(c.skills || [])].some((v) => String(v).toLowerCase().includes(term)))
  }, [data, search])

  const togglePick = (id) =>
    setPicked((p) => (p.includes(id) ? p.filter((x) => x !== id) : p.length < 3 ? [...p, id] : p))
  const job = data?.job

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-3xl font-bold">Candidates</h1>
        <p className="mt-1 text-soft">
          {job ? `Ranked for ${job.title}. Squares show required skills: filled means present, hollow means missing.`
            : 'Ranked by overall profile strength. Pick a job to rank by fit instead.'}
        </p>
      </div>

      <div className="grid gap-3 rounded-lg border border-line bg-surface p-4 md:grid-cols-2 lg:grid-cols-6">
        <label className="text-sm font-medium">Rank for job
          <select className={`${field} mt-1`} value={jobId} onChange={(e) => chooseJob(e.target.value)}>
            <option value="">General profile score</option>
            {jobs.map((j) => <option key={j.jobId} value={j.jobId}>{j.title}</option>)}
          </select>
        </label>
        <label className="text-sm font-medium">Must have skills
          <input className={`${field} mt-1`} placeholder="python, aws" value={skills} onChange={(e) => setSkills(e.target.value)} />
        </label>
        <label className="text-sm font-medium">Education
          <input className={`${field} mt-1`} placeholder="Bachelor, Master" value={education} onChange={(e) => setEducation(e.target.value)} />
        </label>
        <label className="text-sm font-medium">Minimum score: {minScore}
          <input type="range" min="0" max="100" step="5" value={minScore} onChange={(e) => setMinScore(+e.target.value)}
            className="mt-2 w-full accent-brand" />
        </label>
        <label className="text-sm font-medium">Min years
          <input className={`${field} mt-1`} type="number" min="0" max="40" value={minExp} onChange={(e) => setMinExp(e.target.value)} />
        </label>
        <label className="text-sm font-medium">Search
          <input className={`${field} mt-1`} placeholder="Name, email or skill" value={search} onChange={(e) => setSearch(e.target.value)} />
        </label>
      </div>

      <ErrorNote>{error}</ErrorNote>

      <div className="flex items-center justify-between text-sm">
        <span className="text-soft">{loading ? <span className="flex items-center gap-2"><Spinner /> Ranking</span> : `${rows.length} candidate${rows.length === 1 ? '' : 's'}`}</span>
        <Button variant="ghost" disabled={picked.length < 2} onClick={() => setComparing(true)}>
          Compare selected ({picked.length}/3)
        </Button>
      </div>

      {!loading && rows.length === 0 && !error && (
        <div className="rounded-lg border border-dashed border-line p-10 text-center text-soft">
          No candidates match. Upload resumes or loosen the filters.
        </div>
      )}

      <ol className="divide-y divide-line rounded-lg border border-line bg-surface">
        {rows.map((c) => (
          <li key={c.resumeId} className="grid grid-cols-[auto_2.5rem_1fr_auto] items-start gap-4 px-4 py-4">
            <input type="checkbox" className="mt-2 size-4 accent-brand" checked={picked.includes(c.resumeId)}
              onChange={() => togglePick(c.resumeId)} aria-label={`Select ${c.name} to compare`} />
            <span className="mt-0.5 font-display text-lg font-bold text-soft/60 tabular-nums">{c.rank}</span>
            <div className="min-w-0">
              <button onClick={() => setOpenId(c.resumeId)} className="text-left font-semibold hover:text-brand">{c.name}</button>
              <div className="text-sm text-soft">
                {c.level} · {Number(c.experienceYears).toString()} yrs · {c.education}
                {c.email && <> · {c.email}</>}
              </div>
              <div className="mt-2 flex flex-wrap items-center gap-1.5">
                {job && <MatchTicks matched={c.matched} missing={c.missing} />}
                {job ? (
                  <>
                    {c.matched.map((s) => <Chip key={s} tone="match">{s}</Chip>)}
                    {c.missing.map((s) => <Chip key={s} tone="miss">missing {s}</Chip>)}
                  </>
                ) : (c.skills || []).slice(0, 8).map((s) => <Chip key={s}>{s}</Chip>)}
              </div>
            </div>
            <div className="text-right">
              <Score value={c.matchScore} />
              <div className="text-xs text-soft">{job ? 'match' : 'profile'}</div>
            </div>
          </li>
        ))}
      </ol>

      {openId && <CandidateDrawer id={openId} onClose={() => setOpenId(null)}
        onDeleted={() => { setOpenId(null); setPicked((p) => p.filter((x) => x !== openId)); setReload((n) => n + 1) }} />}
      {comparing && <CompareModal candidates={rows.filter((c) => picked.includes(c.resumeId))} job={job} onClose={() => setComparing(false)} />}
    </div>
  )
}
