import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import Navbar from '../components/Navbar'
import {
  assignHRModule,
  fetchHREmployees,
  fetchHRModuleDetail,
} from '../services/learningService'

function HRAssignModulePage() {
  const { moduleId } = useParams()
  const navigate = useNavigate()
  const [moduleTitle, setModuleTitle] = useState('')
  const [employees, setEmployees] = useState([])
  const [selectedIds, setSelectedIds] = useState([])
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    Promise.all([fetchHRModuleDetail(moduleId), fetchHREmployees()])
      .then(([mod, empList]) => {
        if (active) {
          setModuleTitle(mod.title)
          setEmployees(empList)
        }
      })
      .catch((err) => {
        if (active) setError(err?.response?.data?.detail || 'Failed to load assignment data.')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [moduleId])

  const toggleEmployee = (id) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    )
  }

  const handleAssign = async (e) => {
    e.preventDefault()
    setError('')
    if (selectedIds.length === 0) {
      setError('Select at least one employee.')
      return
    }

    setSubmitting(true)
    try {
      await assignHRModule(moduleId, selectedIds)
      navigate('/hr/learning')
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to assign module.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="min-h-screen bg-slate-900 text-slate-100">
      <Navbar />
      <main className="max-w-3xl mx-auto px-4 py-8">
        <Link to="/hr/learning" className="text-sm text-sky-400 hover:text-sky-300">
          &larr; Back to HR Learning
        </Link>

        <h1 className="mt-3 text-2xl font-bold text-white">Assign Module</h1>
        {moduleTitle && <p className="mt-1 text-sm text-slate-400">{moduleTitle}</p>}

        {loading ? (
          <div className="mt-6 text-slate-300">Loading employees...</div>
        ) : (
          <form onSubmit={handleAssign} className="mt-6 space-y-5">
            {error && (
              <div className="rounded-lg bg-red-900/50 border border-red-700 px-4 py-3 text-sm text-red-300">
                {error}
              </div>
            )}

            <div className="rounded-xl bg-slate-800 border border-slate-700 p-6 space-y-3">
              <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-400">
                Select Employees
              </h2>
              {employees.length === 0 ? (
                <p className="text-sm text-slate-400">No registered employees found.</p>
              ) : (
                employees.map((emp) => (
                  <label
                    key={emp.id}
                    className="flex items-center justify-between rounded-lg bg-slate-900/70 border border-slate-700 px-4 py-3 cursor-pointer hover:border-slate-500"
                  >
                    <div>
                      <p className="text-sm font-medium text-white">{emp.full_name}</p>
                      <p className="text-xs text-slate-400">{emp.email}</p>
                    </div>
                    <input
                      type="checkbox"
                      checked={selectedIds.includes(emp.id)}
                      onChange={() => toggleEmployee(emp.id)}
                      className="accent-sky-500 h-4 w-4"
                    />
                  </label>
                ))
              )}
            </div>

            <div className="flex justify-end gap-3">
              <Link
                to="/hr/learning"
                className="rounded-lg bg-slate-700 hover:bg-slate-600 px-5 py-2.5 text-sm font-medium text-white"
              >
                Cancel
              </Link>
              <button
                type="submit"
                disabled={submitting || employees.length === 0}
                className="rounded-lg bg-sky-600 hover:bg-sky-500 disabled:opacity-50 px-6 py-2.5 text-sm font-semibold text-white"
              >
                {submitting ? 'Assigning...' : 'Assign Selected'}
              </button>
            </div>
          </form>
        )}
      </main>
    </div>
  )
}

export default HRAssignModulePage
