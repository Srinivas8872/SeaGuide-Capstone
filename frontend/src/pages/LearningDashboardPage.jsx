import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import Navbar from '../components/Navbar'
import { fetchLearningProgress } from '../services/learningService'

function LearningDashboardPage() {
  const [overview, setOverview] = useState(null)
  const [filter, setFilter] = useState('all')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    fetchLearningProgress()
      .then((data) => {
        if (active) setOverview(data)
      })
      .catch((err) => {
        if (active) {
          setError(err?.response?.data?.detail || 'Failed to load learning modules.')
        }
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  const modules = overview?.modules || []
  const filteredModules = modules.filter((mod) => {
    if (filter === 'completed') return mod.progress.is_completed
    if (filter === 'pending') return !mod.progress.is_completed
    return true
  })

  return (
    <div className="min-h-screen bg-slate-900 text-slate-100">
      <Navbar />
      <main className="max-w-6xl mx-auto px-4 py-8">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-white">My Learning Dashboard</h1>
            <p className="mt-1 text-sm text-slate-400">
              Complete each module sequentially: Theory &rarr; Hands-on &rarr; Quiz.
            </p>
          </div>
        </div>

        {loading && (
          <div className="mt-8 text-slate-300">Loading your learning progress...</div>
        )}

        {error && (
          <div className="mt-6 rounded-lg bg-red-900/50 border border-red-700 px-4 py-3 text-sm text-red-300">
            {error}
          </div>
        )}

        {!loading && !error && overview && (
          <>
            <div className="mt-6 grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div className="rounded-xl bg-slate-800 border border-slate-700 p-5">
                <p className="text-xs uppercase tracking-wider text-slate-400">Assigned Modules</p>
                <p className="mt-2 text-3xl font-bold text-white">{overview.total_modules}</p>
              </div>
              <div className="rounded-xl bg-slate-800 border border-slate-700 p-5">
                <p className="text-xs uppercase tracking-wider text-slate-400">Completed</p>
                <p className="mt-2 text-3xl font-bold text-emerald-400">{overview.completed_modules}</p>
              </div>
              <div className="rounded-xl bg-slate-800 border border-slate-700 p-5">
                <p className="text-xs uppercase tracking-wider text-slate-400">Pending</p>
                <p className="mt-2 text-3xl font-bold text-amber-400">{overview.pending_modules}</p>
              </div>
            </div>

            <div className="mt-6 flex items-center gap-2">
              {['all', 'pending', 'completed'].map((tab) => (
                <button
                  key={tab}
                  type="button"
                  onClick={() => setFilter(tab)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-semibold capitalize transition ${
                    filter === tab
                      ? 'bg-sky-600 text-white'
                      : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
                  }`}
                >
                  {tab}
                </button>
              ))}
            </div>

            {filteredModules.length === 0 ? (
              <div className="mt-6 rounded-xl bg-slate-800/60 border border-slate-700 p-8 text-center text-slate-400">
                No learning modules found for this filter.
              </div>
            ) : (
              <div className="mt-6 grid grid-cols-1 md:grid-cols-2 gap-5">
                {filteredModules.map((mod) => {
                  const p = mod.progress
                  const stepsDone =
                    (p.theory_completed ? 1 : 0) +
                    (p.hands_on_completed ? 1 : 0) +
                    (p.quiz_passed ? 1 : 0)
                  const pct = Math.round((stepsDone / 3) * 100)

                  return (
                    <div
                      key={mod.id}
                      className="rounded-xl bg-slate-800 border border-slate-700 p-6 flex flex-col justify-between"
                    >
                      <div>
                        <div className="flex items-start justify-between gap-3">
                          <h2 className="text-lg font-semibold text-white">{mod.title}</h2>
                          <span
                            className={`shrink-0 rounded-full px-2.5 py-0.5 text-xs font-medium ${
                              p.is_completed
                                ? 'bg-emerald-900/60 text-emerald-300 border border-emerald-700'
                                : 'bg-amber-900/50 text-amber-300 border border-amber-700'
                            }`}
                          >
                            {p.is_completed ? 'Completed' : 'In Progress'}
                          </span>
                        </div>
                        <p className="mt-2 text-sm text-slate-300 line-clamp-2">{mod.description}</p>

                        <div className="mt-4">
                          <div className="flex justify-between text-xs text-slate-400 mb-1">
                            <span>Progress ({stepsDone}/3 stages)</span>
                            <span>{pct}%</span>
                          </div>
                          <div className="h-2 w-full rounded-full bg-slate-900 overflow-hidden">
                            <div
                              className="h-full bg-sky-500 transition-all"
                              style={{ width: `${pct}%` }}
                            />
                          </div>
                        </div>

                        <div className="mt-3 flex flex-wrap gap-2 text-xs">
                          <span className={p.theory_completed ? 'text-emerald-400' : 'text-slate-400'}>
                            {p.theory_completed ? '✓ Theory' : '○ Theory'}
                          </span>
                          <span className={p.hands_on_completed ? 'text-emerald-400' : 'text-slate-400'}>
                            {p.hands_on_completed ? '✓ Hands-on' : '○ Hands-on'}
                          </span>
                          <span className={p.quiz_passed ? 'text-emerald-400' : 'text-slate-400'}>
                            {p.quiz_passed ? '✓ Quiz Passed' : '○ Quiz'}
                          </span>
                          {p.best_score !== null && (
                            <span className="text-sky-400 ml-auto">Best: {p.best_score}%</span>
                          )}
                        </div>
                      </div>

                      <div className="mt-5 pt-4 border-t border-slate-700 flex items-center justify-between">
                        <span className="text-xs text-slate-400">
                          Pass threshold: {mod.passing_score}%
                        </span>
                        <Link
                          to={`/learning/modules/${mod.id}`}
                          className="rounded-lg bg-sky-600 hover:bg-sky-500 px-4 py-2 text-xs font-semibold text-white transition"
                        >
                          Open Module
                        </Link>
                      </div>
                    </div>
                  )
                })}
              </div>
            )}
          </>
        )}
      </main>
    </div>
  )
}

export default LearningDashboardPage
