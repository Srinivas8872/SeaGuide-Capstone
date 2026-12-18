import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import Navbar from '../components/Navbar'
import { fetchAdminUsers } from '../services/authService'

function AdminDashboardPage() {
  const [users, setUsers] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    fetchAdminUsers()
      .then((data) => {
        if (active) setUsers(data)
      })
      .catch((err) => {
        if (active) {
          setError(err?.response?.data?.detail || 'Failed to load user directory.')
        }
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  const employeeCount = users.filter((u) => u.role === 'Employee').length
  const hrCount = users.filter((u) => u.role === 'HR').length
  const adminCount = users.filter((u) => u.role === 'Admin').length

  return (
    <div className="min-h-screen bg-slate-900 text-slate-100 overflow-x-hidden">
      <Navbar />
      <main className="max-w-7xl mx-auto px-4 py-8 space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-white">Admin Dashboard</h1>
            <p className="mt-1 text-sm text-slate-400">
              System user governance and administrative access across SeaGuide modules.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link
              to="/admin/ai-metrics"
              className="rounded-lg bg-indigo-600 hover:bg-indigo-500 px-3.5 py-2 text-xs font-semibold text-white transition"
            >
              AI/ML Metrics
            </Link>
            <Link
              to="/hr/learning"
              className="rounded-lg bg-sky-600 hover:bg-sky-500 px-3.5 py-2 text-xs font-semibold text-white transition"
            >
              HR Learning
            </Link>
            <Link
              to="/hr/attendance"
              className="rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 px-3.5 py-2 text-xs font-semibold text-white transition"
            >
              HR Attendance
            </Link>
            <Link
              to="/hr/timesheets"
              className="rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 px-3.5 py-2 text-xs font-semibold text-white transition"
            >
              HR Timesheets
            </Link>
          </div>
        </div>

        {loading && <div className="text-sm text-slate-300">Loading system users...</div>}

        {error && (
          <div className="rounded-lg bg-red-950/60 border border-red-700 px-4 py-3 text-sm text-red-300">
            {error}
          </div>
        )}

        {!loading && !error && (
          <>
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
              <div className="rounded-xl bg-slate-800 border border-slate-700 p-5">
                <p className="text-xs uppercase tracking-wider text-slate-400">Total Accounts</p>
                <p className="mt-2 text-3xl font-bold text-white">{users.length}</p>
              </div>
              <div className="rounded-xl bg-slate-800 border border-slate-700 p-5">
                <p className="text-xs uppercase tracking-wider text-slate-400">Employees</p>
                <p className="mt-2 text-3xl font-bold text-sky-400">{employeeCount}</p>
              </div>
              <div className="rounded-xl bg-slate-800 border border-slate-700 p-5">
                <p className="text-xs uppercase tracking-wider text-slate-400">HR Users</p>
                <p className="mt-2 text-3xl font-bold text-emerald-400">{hrCount}</p>
              </div>
              <div className="rounded-xl bg-slate-800 border border-slate-700 p-5">
                <p className="text-xs uppercase tracking-wider text-slate-400">Admins</p>
                <p className="mt-2 text-3xl font-bold text-amber-400">{adminCount}</p>
              </div>
            </div>

            <section className="space-y-3">
              <h2 className="text-lg font-semibold text-white">Registered Accounts</h2>
              {users.length === 0 ? (
                <div className="rounded-xl bg-slate-800 border border-slate-700 p-6 text-sm text-slate-400">
                  No accounts found.
                </div>
              ) : (
                <div className="overflow-x-auto rounded-xl border border-slate-700 bg-slate-800">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-950/60 text-slate-400 uppercase">
                      <tr>
                        <th className="px-4 py-3">ID</th>
                        <th className="px-4 py-3">Full Name</th>
                        <th className="px-4 py-3">Email</th>
                        <th className="px-4 py-3">Role</th>
                        <th className="px-4 py-3">Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-700 text-slate-200">
                      {users.map((u) => (
                        <tr key={u.id}>
                          <td className="px-4 py-3 text-slate-400">#{u.id}</td>
                          <td className="px-4 py-3 font-medium text-white">{u.full_name}</td>
                          <td className="px-4 py-3">{u.email}</td>
                          <td className="px-4 py-3">
                            <span
                              className={`rounded-full px-2.5 py-0.5 font-medium ${
                                u.role === 'Admin'
                                  ? 'bg-amber-900/60 text-amber-300'
                                  : u.role === 'HR'
                                  ? 'bg-emerald-900/60 text-emerald-300'
                                  : 'bg-sky-900/60 text-sky-300'
                              }`}
                            >
                              {u.role}
                            </span>
                          </td>
                          <td className="px-4 py-3">
                            {u.is_active ? (
                              <span className="text-emerald-400">Active</span>
                            ) : (
                              <span className="text-red-400">Inactive</span>
                            )}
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

export default AdminDashboardPage
