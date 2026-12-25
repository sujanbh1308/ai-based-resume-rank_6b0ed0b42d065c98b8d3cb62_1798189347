import { useEffect, useRef, useState } from 'react'
import { api } from '../api.js'
import { Spinner } from './ui.jsx'

const SUGGESTIONS = ['Top 3 candidates', 'Who knows Python and AWS?', 'Most common skills', 'How many resumes?']

export default function Chatbot({ onClose }) {
  const [messages, setMessages] = useState([
    { role: 'bot', text: 'Ask me about your analyzed resumes: rankings, skills, experience, or a specific candidate.' },
  ])
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)
  const bottom = useRef(null)

  useEffect(() => { bottom.current?.scrollIntoView({ behavior: 'smooth' }) }, [messages, busy])
  useEffect(() => {
    const onKey = (e) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  async function send(text) {
    const message = text.trim()
    if (!message || busy) return
    setMessages((m) => [...m, { role: 'user', text: message }])
    setInput('')
    setBusy(true)
    try {
      const res = await api.chat(message)
      setMessages((m) => [...m, { role: 'bot', text: res.reply, candidates: res.candidates }])
    } catch (e) {
      setMessages((m) => [...m, { role: 'bot', text: e.message, error: true }])
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="fixed inset-0 z-30 flex justify-end bg-ink/30" onClick={onClose}>
      <aside role="dialog" aria-label="Recruiter assistant" onClick={(e) => e.stopPropagation()}
        className="slide-in flex h-full w-full max-w-md flex-col bg-surface shadow-xl">
        <div className="flex items-center justify-between border-b border-line px-4 py-3">
          <h2 className="font-display text-lg font-bold">Assistant</h2>
          <button onClick={onClose} className="text-sm font-semibold text-soft hover:text-ink">Close</button>
        </div>
        <div className="flex-1 space-y-3 overflow-y-auto px-4 py-4" aria-live="polite">
          {messages.map((m, i) => (
            <div key={i} className={m.role === 'user' ? 'flex justify-end' : ''}>
              <div className={`max-w-[88%] whitespace-pre-line rounded-lg px-3 py-2 text-sm leading-relaxed ${
                m.role === 'user' ? 'bg-brand text-white' : m.error ? 'bg-miss-tint text-miss' : 'bg-paper'}`}>
                {m.text}
                {m.candidates?.length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {m.candidates.map((c) => (
                      <span key={c.resumeId} className="rounded bg-surface px-2 py-0.5 text-xs font-semibold text-ink">
                        {c.name} · {Math.round(c.score)}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ))}
          {busy && <div className="flex items-center gap-2 text-sm text-soft"><Spinner /> Thinking</div>}
          <div ref={bottom} />
        </div>
        <div className="border-t border-line p-4">
          <div className="mb-3 flex flex-wrap gap-2">
            {SUGGESTIONS.map((s) => (
              <button key={s} onClick={() => send(s)}
                className="rounded-full border border-line px-3 py-1 text-xs font-medium text-soft hover:bg-paper hover:text-ink">
                {s}
              </button>
            ))}
          </div>
          <form onSubmit={(e) => { e.preventDefault(); send(input) }} className="flex gap-2">
            <input value={input} onChange={(e) => setInput(e.target.value)} maxLength={500}
              aria-label="Message" placeholder="Ask about your candidates"
              className="flex-1 rounded-md border border-line px-3 py-2 text-sm focus:border-brand" />
            <button disabled={busy || !input.trim()}
              className="rounded-md bg-brand px-4 py-2 text-sm font-semibold text-white hover:bg-brand-dark disabled:bg-soft/40">
              Send
            </button>
          </form>
        </div>
      </aside>
    </div>
  )
}
