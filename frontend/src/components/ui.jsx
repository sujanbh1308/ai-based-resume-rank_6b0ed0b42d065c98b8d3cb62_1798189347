export function Spinner({ className = 'size-4' }) {
  return (
    <svg className={`${className} animate-spin`} viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle cx="12" cy="12" r="9" stroke="currentColor" strokeOpacity="0.25" strokeWidth="3" />
      <path d="M21 12a9 9 0 0 0-9-9" stroke="currentColor" strokeWidth="3" strokeLinecap="round" />
    </svg>
  )
}

const STATUS = {
  PROCESSED: ['Analyzed', 'bg-match-tint text-match'],
  PENDING: ['Processing', 'bg-partial-tint text-partial'],
  FAILED: ['Failed', 'bg-miss-tint text-miss'],
}

export function StatusBadge({ status }) {
  const [label, cls] = STATUS[status] || [status, 'bg-line text-soft']
  return <span className={`inline-block rounded px-2 py-0.5 text-xs font-semibold ${cls}`}>{label}</span>
}

export function Chip({ children, tone = 'plain' }) {
  const tones = {
    plain: 'bg-paper text-soft',
    match: 'bg-match-tint text-match',
    miss: 'bg-miss-tint text-miss',
    brand: 'bg-brand-tint text-brand-dark',
  }
  return <span className={`inline-block rounded px-2 py-0.5 text-xs font-medium ${tones[tone]}`}>{children}</span>
}

/** One square per required skill: filled when the candidate has it, hollow when missing. */
export function MatchTicks({ matched = [], missing = [] }) {
  const total = matched.length + missing.length
  if (!total) return null
  return (
    <span className="inline-flex items-center gap-1" title={`${matched.length} of ${total} required skills`}
      aria-label={`${matched.length} of ${total} required skills matched`}>
      {matched.map((s) => <span key={s} className="size-2.5 rounded-[2px] bg-match" />)}
      {missing.map((s) => <span key={s} className="size-2.5 rounded-[2px] border-[1.5px] border-miss" />)}
    </span>
  )
}

export function Score({ value, size = 'md' }) {
  const v = Number(value) || 0
  const color = v >= 70 ? 'text-match' : v >= 40 ? 'text-partial' : 'text-miss'
  const cls = size === 'lg' ? 'text-5xl' : 'text-2xl'
  return <span className={`font-display font-bold tabular-nums ${cls} ${color}`}>{Math.round(v)}</span>
}

export function Button({ variant = 'primary', className = '', ...props }) {
  const styles = {
    primary: 'bg-brand text-white hover:bg-brand-dark disabled:bg-soft/40',
    ghost: 'border border-line bg-surface text-ink hover:bg-paper disabled:text-soft/50',
    danger: 'border border-miss/40 bg-surface text-miss hover:bg-miss-tint',
  }
  return (
    <button {...props}
      className={`inline-flex items-center justify-center gap-2 rounded-md px-4 py-2 text-sm font-semibold transition-colors disabled:cursor-not-allowed ${styles[variant]} ${className}`} />
  )
}

export function ErrorNote({ children }) {
  return children ? <p role="alert" className="rounded-md bg-miss-tint px-3 py-2 text-sm text-miss">{children}</p> : null
}

export const field = 'w-full rounded-md border border-line bg-surface px-3 py-2 text-sm placeholder:text-soft/60 focus:border-brand'

export function shortDate(iso) {
  if (!iso) return ''
  return new Date(iso).toLocaleDateString(undefined, { day: 'numeric', month: 'short' })
}
