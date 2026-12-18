import { useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import {
  BriefcaseIcon,
  EyeIcon,
  EyeSlashIcon,
  ShieldIcon,
  UserIcon,
} from '../components/Icons'
import { useAuth } from '../context/useAuth'

const ROLE_OPTIONS = [
  {
    value: 'Employee',
    label: 'Employee',
    description: 'Learning, attendance & daily timesheets',
    Icon: UserIcon,
  },
  {
    value: 'HR',
    label: 'HR',
    description: 'Modules, quiz drafts & reviews',
    Icon: BriefcaseIcon,
  },
  {
    value: 'Admin',
    label: 'Admin',
    description: 'System overview & user governance',
    Icon: ShieldIcon,
  },
]

function getDefaultRouteForRole(role) {
  if (role === 'Admin') return '/admin'
  if (role === 'HR') return '/hr/learning'
  return '/learning'
}

function LoginPage() {
  const { user, login, logout, isAuthenticated } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()

  const [selectedRole, setSelectedRole] = useState('Employee')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  if (isAuthenticated && user) {
    return <Navigate to={getDefaultRouteForRole(user.role)} replace />
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')

    if (!email.trim() || !password) {
      setError('Please enter both email and password.')
      return
    }

    setSubmitting(true)
    try {
      const data = await login({ email: email.trim(), password })
      const actualRole = data?.user?.role

      // Verify selected role matches backend-verified user role
      if (actualRole !== selectedRole) {
        await logout()
        setError(
          `Role mismatch: this account is registered as '${actualRole}', not '${selectedRole}'. Please select the matching role.`
        )
        return
      }

      navigate(getDefaultRouteForRole(actualRole), { replace: true })
    } catch (err) {
      const detail = err?.response?.data?.detail
      setError(typeof detail === 'string' ? detail : 'Invalid email or password.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="min-h-screen bg-slate-950 flex items-center justify-center px-4 py-8 overflow-x-hidden">
      <div className="w-full max-w-lg bg-slate-900 border border-slate-800 rounded-2xl p-6 sm:p-8 shadow-xl">
        <div className="text-center">
          <h1 className="text-2xl sm:text-3xl font-bold text-white tracking-tight">
            SeaGuide
          </h1>
          <p className="mt-1.5 text-sm text-slate-400">
            Select your role and sign in to continue
          </p>
        </div>

        {location.state?.registered && (
          <div className="mt-5 rounded-lg bg-emerald-950/60 border border-emerald-700 px-4 py-3 text-sm text-emerald-300">
            Employee registration successful. Please sign in.
          </div>
        )}

        {error && (
          <div
            role="alert"
            className="mt-5 rounded-lg bg-red-950/60 border border-red-700 px-4 py-3 text-sm text-red-300"
          >
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-6 space-y-5">
          <fieldset>
            <legend className="block text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2.5">
              Sign in as
            </legend>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
              {ROLE_OPTIONS.map((option) => {
                const { value, label, description, Icon } = option
                const active = selectedRole === value
                return (
                  <button
                    key={value}
                    type="button"
                    onClick={() => {
                      setSelectedRole(value)
                      setError('')
                    }}
                    aria-pressed={active}
                    className={`rounded-xl border p-3 text-left transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-500 ${
                      active
                        ? 'bg-sky-950/70 border-sky-500 text-white shadow-sm'
                        : 'bg-slate-950/60 border-slate-800 text-slate-300 hover:border-slate-700'
                    }`}
                  >
                    <div className="flex items-center gap-2">
                      <Icon
                        className={`w-4 h-4 shrink-0 ${
                          active ? 'text-sky-400' : 'text-slate-400'
                        }`}
                      />
                      <span className="text-sm font-semibold">{label}</span>
                    </div>
                    <p className="mt-1 text-[11px] text-slate-400 leading-snug">
                      {description}
                    </p>
                  </button>
                )
              })}
            </div>
          </fieldset>

          <div>
            <label htmlFor="email" className="block text-sm font-medium text-slate-300">
              Email Address
            </label>
            <input
              id="email"
              type="email"
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="mt-1.5 w-full rounded-lg bg-slate-950 border border-slate-700 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-sky-500"
              placeholder="you@company.com"
              required
            />
          </div>

          <div>
            <label htmlFor="password" className="block text-sm font-medium text-slate-300">
              Password
            </label>
            <div className="relative mt-1.5">
              <input
                id="password"
                type={showPassword ? 'text' : 'password'}
                autoComplete="current-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3.5 py-2.5 pr-10 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-sky-500"
                placeholder="Enter your password"
                required
              />
              <button
                type="button"
                onClick={() => setShowPassword((prev) => !prev)}
                aria-label={showPassword ? 'Hide password' : 'Show password'}
                className="absolute inset-y-0 right-0 flex items-center px-3 text-slate-400 hover:text-slate-200 focus-visible:outline-none focus-visible:text-sky-400"
              >
                {showPassword ? <EyeSlashIcon /> : <EyeIcon />}
              </button>
            </div>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-lg bg-sky-600 hover:bg-sky-500 disabled:opacity-50 px-4 py-2.5 text-sm font-semibold text-white transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-400"
          >
            {submitting ? 'Signing in...' : `Sign In as ${selectedRole}`}
          </button>
        </form>

        <p className="mt-6 text-center text-sm text-slate-400">
          New employee?{' '}
          <Link
            to="/register"
            className="text-sky-400 hover:text-sky-300 font-medium focus-visible:outline-none focus-visible:underline"
          >
            Create an Employee account
          </Link>
        </p>
      </div>
    </div>
  )
}

export default LoginPage
