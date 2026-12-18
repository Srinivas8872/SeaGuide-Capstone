import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import Navbar from './components/Navbar'
import { useAuth } from './context/useAuth'
import api from './services/api'
import { fetchHRAttendanceReports, fetchTodayAttendance } from './services/attendanceService'
import { fetchHRModules, fetchLearningProgress } from './services/learningService'
import { fetchHRDailyTimesheets, fetchMyDailyTimesheets } from './services/timesheetService'
import { formatDuration, STATE_LABELS } from './utils/timeFormat'

function App() {
  const [backendStatus, setBackendStatus] = useState('Connecting to backend...')
  const [stats, setStats] = useState(null)
  const { user } = useAuth()
  const isHR = user?.role === 'HR' || user?.role === 'Admin'
  const isAdmin = user?.role === 'Admin'

  useEffect(() => {
    let active = true
    api
      .get('/')
      .then((response) => {
        if (active) setBackendStatus(response.data.message)
      })
      .catch(() => {
        if (active) setBackendStatus('Backend connection failed!')
      })

    if (!user) return () => { active = false }

    if (user.role === 'Employee') {
      Promise.all([
        fetchLearningProgress(),
        fetchTodayAttendance(),
        fetchMyDailyTimesheets(),
      ])
        .then(([learning, attendance, timesheets]) => {
          if (active) {
            setStats({
              type: 'employee',
              learning,
              attendance,
              timesheetsCount: timesheets.length,
              latestTimesheet: timesheets[0] || null,
            })
          }
        })
        .catch(() => {})
    } else {
      Promise.all([
        fetchHRModules(),
        fetchHRAttendanceReports(),
        fetchHRDailyTimesheets({ status: 'Submitted' }),
      ])
        .then(([modules, attendance, pendingSheets]) => {
          if (active) {
            setStats({
              type: 'hr',
              modulesCount: modules.length,
              attendance,
              pendingReviews: pendingSheets.length,
            })
          }
        })
        .catch(() => {})
    }

    return () => {
      active = false
    }
  }, [user])

  return (
    <div className="min-h-screen bg-slate-900 text-slate-100 overflow-x-hidden">
      <Navbar />
      <main className="max-w-7xl mx-auto px-4 py-8 space-y-6">
        <div className="rounded-2xl bg-slate-800 border border-slate-700 p-6 flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-xs uppercase tracking-wider text-slate-400">Workspace Overview</p>
            <h1 className="mt-1 text-2xl sm:text-3xl font-bold text-white">
              Welcome, {user?.full_name}
            </h1>
            <p className="mt-1 text-xs text-emerald-400">{backendStatus}</p>
          </div>
          <span className="rounded-full bg-sky-950/70 border border-sky-700 px-3.5 py-1 text-xs font-semibold text-sky-300">
            Role: {user?.role}
          </span>
        </div>

        {stats?.type === 'employee' && (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            <Link
              to="/learning"
              className="rounded-xl bg-slate-800 border border-slate-700 hover:border-sky-500 p-5 transition"
            >
              <p className="text-xs uppercase tracking-wider text-slate-400">Learning Progress</p>
              <p className="mt-2 text-2xl font-bold text-white">
                {stats.learning.completed_modules} / {stats.learning.total_modules} Completed
              </p>
              <p className="mt-1 text-xs text-amber-400">
                {stats.learning.pending_modules} pending module(s)
              </p>
            </Link>

            <Link
              to="/attendance"
              className="rounded-xl bg-slate-800 border border-slate-700 hover:border-emerald-500 p-5 transition"
            >
              <p className="text-xs uppercase tracking-wider text-slate-400">Today&apos;s Attendance</p>
              <p className="mt-2 text-2xl font-bold text-emerald-400">
                {STATE_LABELS[stats.attendance.state] || stats.attendance.state}
              </p>
              <p className="mt-1 text-xs text-slate-300">
                Actual work: {formatDuration(stats.attendance.actual_work_seconds)}
              </p>
            </Link>

            <Link
              to="/timesheets"
              className="rounded-xl bg-slate-800 border border-slate-700 hover:border-indigo-500 p-5 transition"
            >
              <p className="text-xs uppercase tracking-wider text-slate-400">Daily Timesheets</p>
              <p className="mt-2 text-2xl font-bold text-white">
                {stats.timesheetsCount} Recorded
              </p>
              <p className="mt-1 text-xs text-slate-300">
                {stats.latestTimesheet
                  ? `Latest (${stats.latestTimesheet.work_date}): ${stats.latestTimesheet.status}`
                  : 'Create today’s daily timesheet'}
              </p>
            </Link>
          </div>
        )}

        {stats?.type === 'hr' && (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            <Link
              to="/hr/learning"
              className="rounded-xl bg-slate-800 border border-slate-700 hover:border-sky-500 p-5 transition"
            >
              <p className="text-xs uppercase tracking-wider text-slate-400">Learning Modules</p>
              <p className="mt-2 text-2xl font-bold text-white">{stats.modulesCount} Modules</p>
              <p className="mt-1 text-xs text-sky-400">Manage modules, quizzes &amp; assignments</p>
            </Link>

            <Link
              to="/hr/attendance"
              className="rounded-xl bg-slate-800 border border-slate-700 hover:border-emerald-500 p-5 transition"
            >
              <p className="text-xs uppercase tracking-wider text-slate-400">Active Workforce Today</p>
              <p className="mt-2 text-2xl font-bold text-emerald-400">
                {stats.attendance.currently_working_count} Working
              </p>
              <p className="mt-1 text-xs text-slate-300">
                {stats.attendance.currently_on_break_count} on break &bull;{' '}
                {stats.attendance.total_employees} total employees
              </p>
            </Link>

            <Link
              to="/hr/timesheets"
              className="rounded-xl bg-slate-800 border border-slate-700 hover:border-amber-500 p-5 transition"
            >
              <p className="text-xs uppercase tracking-wider text-slate-400">Pending Timesheet Reviews</p>
              <p className="mt-2 text-2xl font-bold text-amber-400">
                {stats.pendingReviews} Submitted
              </p>
              <p className="mt-1 text-xs text-slate-300">Review &amp; approve daily timesheets</p>
            </Link>
          </div>
        )}

        <div className="rounded-2xl bg-slate-800 border border-slate-700 p-6 space-y-4">
          <h2 className="text-base font-semibold text-white">Quick Actions</h2>
          <div className="flex flex-wrap gap-3">
            {!isHR && (
              <>
                <Link
                  to="/learning"
                  className="rounded-lg bg-sky-600 hover:bg-sky-500 px-4 py-2 text-xs font-semibold text-white transition"
                >
                  My Learning
                </Link>
                <Link
                  to="/attendance"
                  className="rounded-lg bg-emerald-600 hover:bg-emerald-500 px-4 py-2 text-xs font-semibold text-white transition"
                >
                  Attendance
                </Link>
                <Link
                  to="/timesheets"
                  className="rounded-lg bg-indigo-600 hover:bg-indigo-500 px-4 py-2 text-xs font-semibold text-white transition"
                >
                  Daily Timesheets
                </Link>
                <Link
                  to="/assistant"
                  className="rounded-lg bg-purple-600 hover:bg-purple-500 px-4 py-2 text-xs font-semibold text-white transition"
                >
                  AI Knowledge Assistant
                </Link>
              </>
            )}
            {isAdmin && (
              <Link
                to="/admin"
                className="rounded-lg bg-amber-600 hover:bg-amber-500 px-4 py-2 text-xs font-semibold text-white transition"
              >
                Admin User Governance
              </Link>
            )}
            {isHR && (
              <>
                <Link
                  to="/hr/learning"
                  className="rounded-lg bg-sky-600 hover:bg-sky-500 px-4 py-2 text-xs font-semibold text-white transition"
                >
                  HR Learning
                </Link>
                <Link
                  to="/hr/ai-quiz"
                  className="rounded-lg bg-slate-700 hover:bg-slate-600 px-4 py-2 text-xs font-semibold text-white transition"
                >
                  HR AI Quiz
                </Link>
                <Link
                  to="/hr/attendance"
                  className="rounded-lg bg-slate-700 hover:bg-slate-600 px-4 py-2 text-xs font-semibold text-white transition"
                >
                  HR Attendance
                </Link>
                <Link
                  to="/hr/timesheets"
                  className="rounded-lg bg-slate-700 hover:bg-slate-600 px-4 py-2 text-xs font-semibold text-white transition"
                >
                  HR Timesheets
                </Link>
              </>
            )}
            <Link
              to="/agent"
              className="rounded-lg bg-cyan-600 hover:bg-cyan-500 px-4 py-2 text-xs font-semibold text-white transition"
            >
              LangGraph AI Agent
            </Link>
          </div>
        </div>
      </main>
    </div>
  )
}

export default App
