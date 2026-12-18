import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import Navbar from '../components/Navbar'
import {
  fetchHREmployees,
  fetchHRModules,
  fetchHRReports,
} from '../services/learningService'

function HRDashboardPage() {
  const navigate = useNavigate()
  const [modules, setModules] = useState([])
  const [reports, setReports] = useState([])
  const [employees, setEmployees] = useState([])
  const [selectedEmployeeId, setSelectedEmployeeId] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    Promise.all([fetchHRModules(), fetchHRReports(), fetchHREmployees()])
      .then(([modData, reportData, employeeData]) => {
        if (active) {
          setModules(modData)
          setReports(reportData)
          setEmployees(employeeData)
        }
      })
      .catch((err) => {
        if (active) setError(err?.response?.data?.detail || 'Failed to load HR learning data.')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  return (
    <div className="min-h-screen bg-slate-900 text-slate-100">
      <Navbar />
      <main className="max-w-6xl mx-auto px-4 py-8 space-y-8">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-white">HR Learning Management</h1>
            <p className="mt-1 text-sm text-slate-400">
              Create onboarding modules, manage quizzes, assign employees, and monitor progress.
            </p>
          </div>
          <Link
            to="/hr/learning/new"
            className="rounded-lg bg-sky-600 hover:bg-sky-500 px-4 py-2.5 text-sm font-semibold text-white transition"
          >
            + Create Module
          </Link>
        </div>

        {loading && <div className="text-slate-300">Loading HR dashboard...</div>}

        {error && (
          <div className="rounded-lg bg-red-900/50 border border-red-700 px-4 py-3 text-sm text-red-300">
            {error}
          </div>
        )}

        {!loading && !error && (
          <>
            <section className="space-y-4">
              <h2 className="text-lg font-semibold text-white">Learning Modules</h2>
              {modules.length === 0 ? (
                <div className="rounded-xl bg-slate-800 border border-slate-700 p-6 text-slate-400 text-sm">
                  No learning modules created yet.
                </div>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {modules.map((mod) => (
                    <div
                      key={mod.id}
                      className="rounded-xl bg-slate-800 border border-slate-700 p-5 flex flex-col justify-between"
                    >
                      <div>
                        <div className="flex items-start justify-between gap-2">
                          <h3 className="text-base font-semibold text-white">{mod.title}</h3>
                          <span
                            className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${
                              mod.is_published
                                ? 'bg-emerald-900/60 text-emerald-300 border border-emerald-700'
                                : 'bg-slate-700 text-slate-300'
                            }`}
                          >
                            {mod.is_published ? 'Published' : 'Draft'}
                          </span>
                        </div>
                        <p className="mt-2 text-xs text-slate-300 line-clamp-2">{mod.description}</p>
                        <div className="mt-3 flex flex-wrap gap-3 text-xs text-slate-400">
                          <span>Pass: {mod.passing_score}%</span>
                          <span>Assigned: {mod.assigned_count}</span>
                          <span>Completed: {mod.completed_count}</span>
                        </div>
                      </div>

                      <div className="mt-4 pt-3 border-t border-slate-700 flex items-center gap-2">
                        <Link
                          to={`/hr/learning/${mod.id}/edit`}
                          className="rounded-lg bg-slate-700 hover:bg-slate-600 px-3 py-1.5 text-xs font-medium text-white transition"
                        >
                          Edit &amp; Quiz
                        </Link>
                        <Link
                          to={`/hr/learning/${mod.id}/assign`}
                          className="rounded-lg bg-sky-600 hover:bg-sky-500 px-3 py-1.5 text-xs font-medium text-white transition"
                        >
                          Assign Employees
                        </Link>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </section>

            <section className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <h2 className="text-lg font-semibold text-white">Employee Progress Overview</h2>
                {employees.length > 0 && (
                  <div className="flex items-center gap-2">
                    <select
                      value={selectedEmployeeId}
                      onChange={(e) => setSelectedEmployeeId(e.target.value)}
                      className="rounded-lg bg-slate-800 border border-slate-700 px-3 py-1.5 text-xs text-white"
                      aria-label="Select employee to view quiz results"
                    >
                      <option value="">Select employee...</option>
                      {employees.map((emp) => (
                        <option key={emp.id} value={emp.id}>
                          {emp.full_name} ({emp.email})
                        </option>
                      ))}
                    </select>
                    <button
                      type="button"
                      disabled={!selectedEmployeeId}
                      onClick={() =>
                        navigate(`/hr/learning/employees/${selectedEmployeeId}/results`)
                      }
                      className="rounded-lg bg-sky-600 hover:bg-sky-500 disabled:opacity-50 px-3 py-1.5 text-xs font-semibold text-white transition"
                    >
                      View Quiz Results
                    </button>
                  </div>
                )}
              </div>
              {reports.length === 0 ? (
                <div className="rounded-xl bg-slate-800 border border-slate-700 p-6 text-slate-400 text-sm">
                  No module assignments yet.
                </div>
              ) : (
                <div className="overflow-x-auto rounded-xl border border-slate-700 bg-slate-800">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-950/60 text-slate-400 uppercase">
                      <tr>
                        <th className="px-4 py-3">Employee</th>
                        <th className="px-4 py-3">Module</th>
                        <th className="px-4 py-3">Theory</th>
                        <th className="px-4 py-3">Hands-on</th>
                        <th className="px-4 py-3">Best Score</th>
                        <th className="px-4 py-3">Attempts</th>
                        <th className="px-4 py-3">Status</th>
                        <th className="px-4 py-3">Results</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-700 text-slate-200">
                      {reports.map((row) => (
                        <tr key={`${row.module_id}-${row.employee_id}`}>
                          <td className="px-4 py-3">
                            <p className="font-medium text-white">{row.employee_name}</p>
                            <p className="text-slate-400">{row.employee_email}</p>
                          </td>
                          <td className="px-4 py-3">{row.module_title}</td>
                          <td className="px-4 py-3">{row.theory_completed ? '✓' : '—'}</td>
                          <td className="px-4 py-3">{row.hands_on_completed ? '✓' : '—'}</td>
                          <td className="px-4 py-3">
                            {row.best_score !== null ? `${row.best_score}%` : '—'}
                          </td>
                          <td className="px-4 py-3">{row.attempts_count}</td>
                          <td className="px-4 py-3">
                            <span
                              className={`rounded-full px-2.5 py-0.5 font-medium ${
                                row.is_completed
                                  ? 'bg-emerald-900/60 text-emerald-300'
                                  : 'bg-amber-900/50 text-amber-300'
                              }`}
                            >
                              {row.is_completed ? 'Completed' : 'Pending'}
                            </span>
                          </td>
                          <td className="px-4 py-3">
                            <Link
                              to={`/hr/learning/employees/${row.employee_id}/results`}
                              className="text-sky-400 hover:text-sky-300 font-medium"
                            >
                              View Results
                            </Link>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
          </>
        )}
      </main>
    </div>
  )
}

export default HRDashboardPage
