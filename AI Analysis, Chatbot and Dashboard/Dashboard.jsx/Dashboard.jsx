import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api.js'
import { useAuth } from '../auth.jsx'
import { ErrorNote, Spinner, StatusBadge, shortDate } from '../components/ui.jsx'

function Figure({ label, value, hint }) {
  return (
    <div className="px-6 first:pl-0">
      <div className="font-display text-4xl font-bold tabular-nums">{value}</div>
      <div className="mt-1 text-sm font-medium text-soft">{label}</div>
      {hint && <div className="text-xs text-soft/70">{hint}</div>}
    </div>
  )
}

export default function Dashboard() {
  const { user } = useAuth()
  const [stats, setStats] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let alive = true
    const load = () => api.stats().then((s) => alive && setStats(s)).catch((e) => alive && setError(e.message))
    load()
    const t = setInterval(load, 8000) // pick up newly processed resumes
    return () => { alive = false; clearInterval(t) }
  }, [])

  if (error) return <ErrorNote>{error}</ErrorNote>
  if (!stats) return <div className="flex items-center gap-2 text-soft"><Spinner /> Loading dashboard</div>

  const maxSkill = Math.max(1, ...stats.topSkills.map((s) => s.count))
  const maxDay = Math.max(1, ...stats.uploadsByDay.map((d) => d.count))

  return (
    <div className="space-y-10">
      <div>
        <h1 className="font-display text-3xl font-bold">Hello, {user.name.split(' ')[0]}</h1>
        <p className="mt-1 text-soft">Here is where your screening stands.</p>
      </div>

      <div className="grid grid-cols-2 gap-y-6 divide-line rounded-lg border border-line bg-surface p-6 md:grid-cols-5 md:divide-x">
        <Figure label="Resumes uploaded" value={stats.total} />
        <Figure label="Candidates" value={stats.candidateCount ?? stats.processed} />
        <Figure label="Analyzed" value={stats.processed} hint={stats.pending ? `${stats.pending} still processing` : ''} />
        <Figure label="Average profile score" value={stats.averageScore} hint="out of 100" />
        <Figure label="Shortlisted" value={stats.shortlisted} />
        <Figure label="Failed" value={stats.failed} hint={stats.failed ? 'see history below' : 'all good'} />
      </div>

      {stats.total === 0 ? (
        <div className="rounded-lg border border-dashed border-line p-10 text-center">
          <p className="font-display text-xl font-bold">No resumes yet</p>
          <p className="mt-1 text-soft">Upload PDF or DOCX resumes to see rankings and insights.</p>
          <Link to="/upload" className="mt-4 inline-block rounded-md bg-brand px-4 py-2 text-sm font-semibold text-white hover:bg-brand-dark">
            Upload resumes
          </Link>
        </div>
      ) : (
        <>
          <div className="grid gap-10 lg:grid-cols-2">
            <section>
              <h2 className="font-display text-xl font-bold">Most common skills</h2>
              <ul className="mt-4 space-y-2">
                {stats.topSkills.length === 0 && <li className="text-sm text-soft">No skills detected yet.</li>}
                {stats.topSkills.map((s) => (
                  <li key={s.skill} className="grid grid-cols-[7rem_1fr_2rem] items-center gap-3 text-sm">
                    <span className="truncate font-medium">{s.skill}</span>
                    <span className="h-2.5 rounded-sm bg-line">
                      <span className="block h-full rounded-sm bg-brand" style={{ width: `${(s.count / maxSkill) * 100}%` }} />
                    </span>
                    <span className="tabular-nums text-soft">{s.count}</span>
                  </li>
                ))}
              </ul>
            </section>
            <section>
              <h2 className="font-display text-xl font-bold">Uploads, last 14 days</h2>
              <div className="mt-4 flex h-36 items-end gap-1.5" role="img" aria-label="Uploads per day for the last 14 days">
                {stats.uploadsByDay.map((d) => (
                  <div key={d.date} className="flex flex-1 flex-col items-center justify-end gap-1" title={`${d.date}: ${d.count}`}>
                    <div className={`w-full rounded-t-sm ${d.count ? 'bg-brand' : 'bg-line'}`}
                      style={{ height: `${d.count ? Math.max(8, (d.count / maxDay) * 100) : 4}%` }} />
                  </div>
                ))}
              </div>
              <div className="mt-1 flex justify-between text-xs text-soft">
                <span>{shortDate(stats.uploadsByDay[0].date)}</span><span>Today</span>
              </div>
            </section>
          </div>

          <section>
            <h2 className="font-display text-xl font-bold">Upload history</h2>
            <div className="mt-3 overflow-x-auto rounded-lg border border-line bg-surface">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-line text-soft">
                  <tr><th className="px-4 py-2 font-medium">File</th><th className="px-4 py-2 font-medium">Candidate</th>
                    <th className="px-4 py-2 font-medium">Uploaded</th><th className="px-4 py-2 font-medium">Status</th>
                    <th className="px-4 py-2 text-right font-medium">Score</th></tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {stats.recent.map((r) => (
                    <tr key={r.resumeId}>
                      <td className="max-w-[14rem] truncate px-4 py-2.5">{r.filename}</td>
                      <td className="px-4 py-2.5">{r.name || <span className="text-soft">-</span>}</td>
                      <td className="px-4 py-2.5 text-soft">{shortDate(r.uploadedAt)}</td>
                      <td className="px-4 py-2.5">
                        <StatusBadge status={r.status} />
                        {r.errorMessage && <div className="mt-1 text-xs text-miss">{r.errorMessage}</div>}
                      </td>
                      <td className="px-4 py-2.5 text-right tabular-nums">{r.status === 'PROCESSED' ? Math.round(r.score) : ''}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Link to="/candidates" className="mt-3 inline-block text-sm font-semibold text-brand hover:text-brand-dark">
              View ranked candidates
            </Link>
          </section>
        </>
      )}
    </div>
  )
}
