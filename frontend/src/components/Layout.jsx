import { useState } from 'react'
import { NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../auth.jsx'
import Chatbot from './Chatbot.jsx'

const links = [
  ['/', 'Dashboard'],
  ['/upload', 'Upload'],
  ['/candidates', 'Candidates'],
  ['/jobs', 'Jobs'],
]

export default function Layout() {
  const { user, signOut } = useAuth()
  const [chatOpen, setChatOpen] = useState(false)
  return (
    <div className="min-h-screen">
      <header className="border-b border-line bg-surface">
        <div className="mx-auto flex max-w-6xl items-center gap-6 px-4 py-3">
          <span className="font-display text-xl font-bold tracking-tight">Shortlist</span>
          <nav className="flex flex-1 gap-1 overflow-x-auto" aria-label="Main">
            {links.map(([to, label]) => (
              <NavLink key={to} to={to} end={to === '/'}
                className={({ isActive }) =>
                  `rounded-md px-3 py-1.5 text-sm font-medium ${isActive ? 'bg-brand-tint text-brand-dark' : 'text-soft hover:text-ink'}`}>
                {label}
              </NavLink>
            ))}
          </nav>
          <button onClick={() => setChatOpen(true)}
            className="rounded-md border border-line px-3 py-1.5 text-sm font-semibold hover:bg-paper">
            Ask assistant
          </button>
          <div className="hidden items-center gap-3 text-sm sm:flex">
            <span className="text-soft">{user.name}</span>
            <button onClick={signOut} className="font-semibold text-brand hover:text-brand-dark">Log out</button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-8">
        <Outlet />
      </main>
      {chatOpen && <Chatbot onClose={() => setChatOpen(false)} />}
    </div>
  )
}
