import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import Navbar from '../components/Navbar'
import { fetchModuleOverview } from '../services/learningService'

function ModuleDetailPage() {
  const { moduleId } = useParams()
  const [moduleData, setModuleData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    fetchModuleOverview(moduleId)
      .then((data) => {
        if (active) setModuleData(data)
      })
      .catch((err) => {
        if (active) {
          setError(err?.response?.data?.detail || 'Unable to load module details.')
        }
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [moduleId])

  const p = moduleData?.progress

  return (
    <div className="min-h-screen bg-slate-900 text-slate-100">
      <Navbar />
      <main className="max-w-4xl mx-auto px-4 py-8">
        <Link to="/learning" className="text-sm text-sky-400 hover:text-sky-300">
          &larr; Back to My Learning
        </Link>

        {loading && <div className="mt-6 text-slate-300">Loading module...</div>}

        {error && (
          <div className="mt-6 rounded-lg bg-red-900/50 border border-red-700 px-4 py-3 text-sm text-red-300">
            {error}
          </div>
        )}

        {!loading && !error && moduleData && (
          <div className="mt-4 space-y-6">
            <div className="rounded-xl bg-slate-800 border border-slate-700 p-6">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <h1 className="text-2xl font-bold text-white">{moduleData.title}</h1>
                <span
                  className={`rounded-full px-3 py-1 text-xs font-semibold ${
                    p.is_completed
                      ? 'bg-emerald-900/60 text-emerald-300 border border-emerald-700'
                      : 'bg-amber-900/50 text-amber-300 border border-amber-700'
                  }`}
                >
                  {p.is_completed ? 'Module Completed' : 'In Progress'}
                </span>
              </div>

              <p className="mt-3 text-slate-300">{moduleData.description}</p>

              {moduleData.learning_objectives?.length > 0 && (
                <div className="mt-5">
                  <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-400">
                    Learning Objectives
                  </h2>
                  <ul className="mt-2 list-disc list-inside space-y-1 text-sm text-slate-200">
                    {moduleData.learning_objectives.map((obj, idx) => (
                      <li key={idx}>{obj}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>

            <div className="rounded-xl bg-slate-800 border border-slate-700 p-6">
              <h2 className="text-lg font-semibold text-white">Learning Sequence</h2>
              <p className="mt-1 text-xs text-slate-400">
                Passing score required: {moduleData.passing_score}%
              </p>

              <div className="mt-5 space-y-4">
                {/* Step 1: Theory */}
                <div className="rounded-lg bg-slate-900/80 border border-slate-700 p-4 flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <p className="text-sm font-semibold text-white">1. Theory</p>
                    <p className="text-xs text-slate-400">
                      {p.theory_completed ? 'Completed' : 'Read the theory material and mark complete'}
                    </p>
                  </div>
                  <Link
                    to={`/learning/modules/${moduleId}/theory`}
                    className="rounded-lg bg-sky-600 hover:bg-sky-500 px-4 py-2 text-xs font-semibold text-white transition"
                  >
                    {p.theory_completed ? 'Review Theory' : 'Start Theory'}
                  </Link>
                </div>

                {/* Step 2: Hands-on */}
                <div className="rounded-lg bg-slate-900/80 border border-slate-700 p-4 flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <p className="text-sm font-semibold text-white">2. Hands-on Activity</p>
                    <p className="text-xs text-slate-400">
                      {!p.theory_completed
                        ? 'Locked: complete Theory first'
                        : p.hands_on_completed
                        ? 'Completed'
                        : 'Follow the practical instructions and mark complete'}
                    </p>
                  </div>
                  {p.theory_completed ? (
                    <Link
                      to={`/learning/modules/${moduleId}/hands-on`}
                      className="rounded-lg bg-sky-600 hover:bg-sky-500 px-4 py-2 text-xs font-semibold text-white transition"
                    >
                      {p.hands_on_completed ? 'Review Hands-on' : 'Open Hands-on'}
                    </Link>
                  ) : (
                    <span className="rounded-lg bg-slate-800 border border-slate-700 px-4 py-2 text-xs text-slate-500">
                      Locked
                    </span>
                  )}
                </div>

                {/* Step 3: Quiz */}
                <div className="rounded-lg bg-slate-900/80 border border-slate-700 p-4 flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <p className="text-sm font-semibold text-white">3. Assessment Quiz</p>
                    <p className="text-xs text-slate-400">
                      {!moduleData.has_quiz
                        ? 'No quiz configured for this module'
                        : !p.hands_on_completed
                        ? 'Locked: complete Theory and Hands-on first'
                        : p.quiz_passed
                        ? `Passed (Best score: ${p.best_score}%)`
                        : 'Attempt the quiz to complete this module'}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    {moduleData.has_quiz && p.hands_on_completed && (
                      <>
                        <Link
                          to={`/learning/modules/${moduleId}/quiz`}
                          className="rounded-lg bg-sky-600 hover:bg-sky-500 px-4 py-2 text-xs font-semibold text-white transition"
                        >
                          {p.best_score !== null ? 'Retake Quiz' : 'Start Quiz'}
                        </Link>
                        {p.best_score !== null && (
                          <Link
                            to={`/learning/modules/${moduleId}/results`}
                            className="rounded-lg bg-slate-700 hover:bg-slate-600 px-4 py-2 text-xs font-semibold text-white transition"
                          >
                            View Results
                          </Link>
                        )}
                      </>
                    )}
                    {moduleData.has_quiz && !p.hands_on_completed && (
                      <span className="rounded-lg bg-slate-800 border border-slate-700 px-4 py-2 text-xs text-slate-500">
                        Locked
                      </span>
                    )}
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  )
}

export default ModuleDetailPage
