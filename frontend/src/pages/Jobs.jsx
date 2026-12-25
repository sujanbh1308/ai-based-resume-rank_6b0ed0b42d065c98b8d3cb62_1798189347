import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api.js'
import { Button, Chip, ErrorNote, Spinner, field } from '../components/ui.jsx'

const empty = { title: '', description: '', requiredSkills: '', minExperience: '' }

export default function Jobs() {
  const [jobs, setJobs] = useState(null)
  const [form, setForm] = useState(empty)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  const load = () => api.jobs().then((r) => setJobs(r.jobs)).catch((e) => setError(e.message))
  useEffect(() => { load() }, [])

  async function create(e) {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      await api.createJob({ ...form, minExperience: Number(form.minExperience) || 0 })
      setForm(empty)
      await load()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function remove(id) {
    try { await api.deleteJob(id); await load() } catch (e) { setError(e.message) }
  }

  return (
    <div className="grid gap-10 lg:grid-cols-[1fr_1.2fr]">
      <form onSubmit={create} className="space-y-4 self-start">
        <div>
          <h1 className="font-display text-3xl font-bold">Jobs</h1>
          <p className="mt-1 text-soft">Describe a role, then rank your candidates against it.</p>
        </div>
        <label className="block text-sm font-medium">Job title
          <input className={`${field} mt-1`} value={form.title} onChange={set('title')} placeholder="Backend Engineer" required />
        </label>
        <label className="block text-sm font-medium">Description
          <textarea className={`${field} mt-1 min-h-28`} value={form.description} onChange={set('description')}
            placeholder="Paste the job description. Skills mentioned here are detected automatically if you leave the list below empty." />
        </label>
        <label className="block text-sm font-medium">Required skills (comma separated)
          <input className={`${field} mt-1`} value={form.requiredSkills} onChange={set('requiredSkills')} placeholder="Python, AWS, DynamoDB" />
        </label>
        <label className="block text-sm font-medium">Minimum years of experience
          <input className={`${field} mt-1`} type="number" min="0" max="40" value={form.minExperience} onChange={set('minExperience')} />
        </label>
        <ErrorNote>{error}</ErrorNote>
        <Button disabled={busy}>{busy && <Spinner />}Save job</Button>
      </form>

      <section>
        <h2 className="font-display text-xl font-bold">Your jobs</h2>
        {!jobs && <div className="mt-4 flex items-center gap-2 text-soft"><Spinner /> Loading</div>}
        {jobs?.length === 0 && <p className="mt-3 text-sm text-soft">No jobs yet. Add one to rank by fit.</p>}
        <ul className="mt-3 divide-y divide-line rounded-lg border border-line bg-surface empty:hidden">
          {jobs?.map((j) => (
            <li key={j.jobId} className="space-y-2 px-4 py-4">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="font-semibold">{j.title}</div>
                  <div className="text-xs text-soft">{j.minExperience ? `${j.minExperience}+ years` : 'Any experience'}</div>
                </div>
                <div className="flex gap-3 text-sm font-semibold">
                  <Link to={`/candidates?job=${j.jobId}`} className="text-brand hover:text-brand-dark">Rank candidates</Link>
                  <button onClick={() => remove(j.jobId)} className="text-miss hover:underline">Delete</button>
                </div>
              </div>
              <div className="flex flex-wrap gap-1.5">
                {j.requiredSkills.length ? j.requiredSkills.map((s) => <Chip key={s} tone="brand">{s}</Chip>)
                  : <span className="text-xs text-soft">No skills detected</span>}
              </div>
            </li>
          ))}
        </ul>
      </section>
    </div>
  )
}
