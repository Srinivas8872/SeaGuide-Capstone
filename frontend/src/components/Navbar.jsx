import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/useAuth'
import { CloseIcon, MenuIcon } from './Icons'

function Navbar() {
  const { user, logout } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()
  const [mobileOpen, setMobileOpen] = useState(false)

  const role = user?.role
  const isHR = role === 'HR' || role === 'Admin'
  const isAdmin = role === 'Admin'

  const handleLogout = async () => {
    setMobileOpen(false)
    await logout()
    navigate('/login', { replace: true })
  }

  const navItems = [
    { to: '/', label: 'Overview', show: true },
    { to: '/admin', label: 'Admin', show: isAdmin },
    { to: '/admin/ai-metrics', label: 'AI/ML Metrics', show: isAdmin },
    { to: '/learning', label: 'My Learning', show: !isHR },
    { to: '/attendance', label: 'Attendance', show: !isHR },
    { to: '/timesheets', label: 'Timesheets', show: !isHR },
    { to: '/hr/learning', label: 'HR Learning', show: isHR },
    { to: '/hr/ai-quiz', label: 'HR AI Quiz', show: isHR },
    { to: '/hr/attendance', label: 'HR Attendance', show: isHR },
    { to: '/hr/timesheets', label: 'HR Timesheets', show: isHR },
    { to: '/agent', label: 'AI Agent', show: true },
  ].filter((item) => item.show)

  const isActive = (prefix) =>
    location.pathname === prefix ||
    (prefix !== '/' && location.pathname.startsWith(prefix))

  const linkClass = (prefix) =>
    `px-3 py-2 rounded-lg text-xs lg:text-sm font-medium whitespace-nowrap transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-500 ${
      isActive(prefix)
        ? 'bg-sky-600 text-white shadow-sm'
        : 'text-slate-300 hover:bg-slate-800 hover:text-white'
    }`

  return (
    <header className="sticky top-0 z-30 bg-slate-950/95 backdrop-blur border-b border-slate-800">
      <div className="max-w-7xl mx-auto px-4 py-3 flex items-center justify-between gap-3">
        <div className="flex items-center gap-4 min-w-0">
          <Link
            to="/"
            className="text-lg font-bold text-white tracking-tight shrink-0 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-500 rounded"
          >
            SeaGuide
          </Link>

          <nav className="hidden lg:flex items-center gap-1" aria-label="Main navigation">
            {navItems.map((item) => (
              <Link key={item.to} to={item.to} className={linkClass(item.to)}>
                {item.label}
              </Link>
            ))}
          </nav>
        </div>

        <div className="hidden lg:flex items-center gap-3 shrink-0">
          {user && (
            <span className="text-xs text-slate-300 bg-slate-900 border border-slate-700 px-3 py-1.5 rounded-full">
              {user.full_name} &bull; <span className="text-sky-400 font-medium">{user.role}</span>
            </span>
          )}
          <button
            type="button"
            onClick={handleLogout}
            className="rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 px-3.5 py-1.5 text-xs font-semibold text-slate-200 transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-500"
          >
            Sign Out
          </button>
        </div>

        <button
          type="button"
          onClick={() => setMobileOpen((prev) => !prev)}
          aria-expanded={mobileOpen}
          aria-label="Toggle navigation menu"
          className="lg:hidden rounded-lg bg-slate-900 border border-slate-700 p-2 text-slate-200 hover:bg-slate-800 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-500"
        >
          {mobileOpen ? <CloseIcon /> : <MenuIcon />}
        </button>
      </div>

      {mobileOpen && (
        <div className="lg:hidden border-t border-slate-800 bg-slate-950 px-4 py-4 space-y-3">
          {user && (
            <div className="rounded-lg bg-slate-900 border border-slate-800 px-3 py-2 text-xs text-slate-300">
              <p className="font-semibold text-white">{user.full_name}</p>
              <p className="text-slate-400">
                {user.email} &bull; Role: {user.role}
              </p>
            </div>
          )}

          <nav className="flex flex-col gap-1" aria-label="Mobile navigation">
            {navItems.map((item) => (
              <Link
                key={item.to}
                to={item.to}
                onClick={() => setMobileOpen(false)}
                className={linkClass(item.to)}
              >
                {item.label}
              </Link>
            ))}
          </nav>

          <button
            type="button"
            onClick={handleLogout}
            className="w-full rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 px-4 py-2.5 text-xs font-semibold text-white transition"
          >
            Sign Out
          </button>
        </div>
      )}
    </header>
  )
}

export default Navbar
