import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import Navbar from '../components/Navbar'
import { approveAIQuizDraft, generateAIQuizDraft } from '../services/aiService'
import {
  createHRModule,
  fetchHRModuleDetail,
  updateHRModule,
} from '../services/learningService'

const emptyQuestion = (index) => ({
  question_text: '',
  explanation: '',
  order_index: index,
  options: [
    { option_text: '', is_correct: true },
    { option_text: '', is_correct: false },
  ],
})

function HRModuleFormPage() {
  const { moduleId } = useParams()
  const isEdit = Boolean(moduleId)
  const navigate = useNavigate()

  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [objectivesText, setObjectivesText] = useState('')
  const [passingScore, setPassingScore] = useState(70)
  const [isPublished, setIsPublished] = useState(true)
  const [isPublicToAll, setIsPublicToAll] = useState(false)
  const [theoryTitle, setTheoryTitle] = useState('Theory')
  const [theoryContent, setTheoryContent] = useState('')
  const [handsOnTitle, setHandsOnTitle] = useState('Hands-On Activity')
  const [handsOnContent, setHandsOnContent] = useState('')

  const [includeQuiz, setIncludeQuiz] = useState(true)
  const [quizTitle, setQuizTitle] = useState('Module Assessment')
  const [allowRetakes, setAllowRetakes] = useState(true)
  const [questions, setQuestions] = useState([emptyQuestion(1)])

  const [aiDifficulty, setAiDifficulty] = useState('medium')
  const [aiQuestionCount, setAiQuestionCount] = useState(5)
  const [aiStatus, setAiStatus] = useState('ready') // ready | generating | success | empty | error
  const [aiMessage, setAiMessage] = useState('')
  const [aiDraftId, setAiDraftId] = useState(null)
  const [aiDraftQuestions, setAiDraftQuestions] = useState([])
  const [aiDraftTitle, setAiDraftTitle] = useState('')

  const [loading, setLoading] = useState(isEdit)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!isEdit) return
    let active = true
    fetchHRModuleDetail(moduleId)
      .then((data) => {
        if (!active) return
        setTitle(data.title)
        setDescription(data.description)
        setObjectivesText((data.learning_objectives || []).join('\n'))
        setPassingScore(data.passing_score)
        setIsPublished(data.is_published)
        setIsPublicToAll(data.is_public_to_all)

        const theory = data.stages?.find((s) => s.stage_type === 'theory')
        const handsOn = data.stages?.find((s) => s.stage_type === 'hands_on')
        if (theory) {
          setTheoryTitle(theory.title)
          setTheoryContent(theory.content)
        }
        if (handsOn) {
          setHandsOnTitle(handsOn.title)
          setHandsOnContent(handsOn.content)
        }

        if (data.quiz) {
          setIncludeQuiz(true)
          setQuizTitle(data.quiz.title)
          setAllowRetakes(data.quiz.allow_retakes)
          setQuestions(
            data.quiz.questions.map((q, idx) => ({
              question_text: q.question_text,
              explanation: q.explanation || '',
              order_index: idx + 1,
              options: q.options.map((o) => ({
                option_text: o.option_text,
                is_correct: o.is_correct,
              })),
            }))
          )
        } else {
          setIncludeQuiz(false)
        }
      })
      .catch((err) => {
        if (active) setError(err?.response?.data?.detail || 'Failed to load module.')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [isEdit, moduleId])

  const updateQuestion = (qIdx, patch) => {
    setQuestions((prev) =>
      prev.map((q, i) => (i === qIdx ? { ...q, ...patch } : q))
    )
  }

  const setCorrectOption = (qIdx, oIdx) => {
    setQuestions((prev) =>
      prev.map((q, i) =>
        i === qIdx
          ? {
              ...q,
              options: q.options.map((o, j) => ({ ...o, is_correct: j === oIdx })),
            }
          : q
      )
    )
  }

  const updateOptionText = (qIdx, oIdx, text) => {
    setQuestions((prev) =>
      prev.map((q, i) =>
        i === qIdx
          ? {
              ...q,
              options: q.options.map((o, j) => (j === oIdx ? { ...o, option_text: text } : o)),
            }
          : q
      )
    )
  }

  const addOption = (qIdx) => {
    setQuestions((prev) =>
      prev.map((q, i) =>
        i === qIdx
          ? { ...q, options: [...q.options, { option_text: '', is_correct: false }] }
          : q
      )
    )
  }

  const handleGenerateWithAI = async () => {
    setAiMessage('')
    if (theoryContent.trim().length < 10 || handsOnContent.trim().length < 10) {
      setAiStatus('error')
      setAiMessage('Please provide both Theory Content and Hands-on Instructions before generating a quiz.')
      return
    }

    setAiStatus('generating')
    try {
      const objectives = objectivesText
        .split('\n')
        .map((line) => line.trim())
        .filter(Boolean)

      const draft = await generateAIQuizDraft({
        moduleId: isEdit ? moduleId : null,
        title: title.trim() || 'Learning Module',
        description: description.trim() || '',
        learningObjectives: objectives,
        theoryContent: theoryContent.trim(),
        handsOnContent: handsOnContent.trim(),
        questionCount: Number(aiQuestionCount),
        difficulty: aiDifficulty,
      })

      const generated = draft?.questions_json || []
      if (generated.length === 0) {
        setAiStatus('empty')
        setAiMessage('No valid questions were generated from the supplied content.')
        return
      }

      setAiDraftId(draft.id || 0)
      setAiDraftTitle(draft.title || quizTitle)
      setAiDraftQuestions(generated)
      setAiStatus('success')
      setAiMessage(
        `Generated ${generated.length} ${aiDifficulty} question(s). Draft awaiting HR approval.`
      )
    } catch (err) {
      setAiStatus('error')
      setAiMessage(err?.response?.data?.detail || 'AI quiz generation failed.')
    }
  }

  const updateDraftQuestion = (qIdx, patch) => {
    setAiDraftQuestions((prev) =>
      prev.map((q, i) => (i === qIdx ? { ...q, ...patch } : q))
    )
  }

  const setDraftCorrectOption = (qIdx, oIdx) => {
    setAiDraftQuestions((prev) =>
      prev.map((q, i) =>
        i === qIdx
          ? {
              ...q,
              options: q.options.map((o, j) => ({ ...o, is_correct: j === oIdx })),
            }
          : q
      )
    )
  }

  const updateDraftOptionText = (qIdx, oIdx, text) => {
    setAiDraftQuestions((prev) =>
      prev.map((q, i) =>
        i === qIdx
          ? {
              ...q,
              options: q.options.map((o, j) => (j === oIdx ? { ...o, option_text: text } : o)),
            }
          : q
      )
    )
  }

  const handleApproveDraft = async () => {
    if (aiDraftQuestions.length === 0) return
    setError('')
    const formattedQuestions = aiDraftQuestions.map((q, idx) => ({
      question_text: q.question_text,
      explanation: q.explanation || '',
      order_index: idx + 1,
      options: q.options.map((o) => ({
        option_text: o.option_text,
        is_correct: Boolean(o.is_correct),
      })),
    }))

    if (isEdit && aiDraftId && aiDraftId > 0) {
      try {
        await approveAIQuizDraft(aiDraftId, 'Approved via Module Editor', {
          title: aiDraftTitle || quizTitle,
          allow_retakes: allowRetakes,
          questions: formattedQuestions,
        })
      } catch (err) {
        setError(err?.response?.data?.detail || 'Failed to approve AI draft.')
        return
      }
    }

    setQuizTitle(aiDraftTitle || quizTitle)
    setQuestions(formattedQuestions)
    setAiDraftQuestions([])
    setAiDraftId(null)
    setAiStatus('ready')
    setAiMessage('AI quiz draft approved and applied to this module.')
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')

    const objectives = objectivesText
      .split('\n')
      .map((line) => line.trim())
      .filter(Boolean)

    const payload = {
      title: title.trim(),
      description: description.trim(),
      learning_objectives: objectives,
      passing_score: Number(passingScore),
      is_published: isPublished,
      is_public_to_all: isPublicToAll,
      theory_title: theoryTitle.trim(),
      theory_content: theoryContent.trim(),
      hands_on_title: handsOnTitle.trim(),
      hands_on_content: handsOnContent.trim(),
      quiz: includeQuiz
        ? {
            title: quizTitle.trim(),
            allow_retakes: allowRetakes,
            questions: questions.map((q, idx) => ({
              question_text: q.question_text.trim(),
              explanation: q.explanation.trim() || null,
              order_index: idx + 1,
              options: q.options.map((o) => ({
                option_text: o.option_text.trim(),
                is_correct: o.is_correct,
              })),
            })),
          }
        : null,
    }

    setSubmitting(true)
    try {
      if (isEdit) {
        await updateHRModule(moduleId, payload)
      } else {
        await createHRModule(payload)
      }
      navigate('/hr/learning')
    } catch (err) {
      const detail = err?.response?.data?.detail
      if (Array.isArray(detail) && detail.length > 0) {
        setError(detail[0]?.msg || 'Validation failed.')
      } else {
        setError(typeof detail === 'string' ? detail : 'Failed to save module.')
      }
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="min-h-screen bg-slate-900 text-slate-100">
      <Navbar />
      <main className="max-w-4xl mx-auto px-4 py-8">
        <Link to="/hr/learning" className="text-sm text-sky-400 hover:text-sky-300">
          &larr; Back to HR Learning
        </Link>

        <h1 className="mt-3 text-2xl font-bold text-white">
          {isEdit ? 'Edit Learning Module' : 'Create Learning Module'}
        </h1>

        {loading ? (
          <div className="mt-6 text-slate-300">Loading module...</div>
        ) : (
          <form onSubmit={handleSubmit} className="mt-6 space-y-6">
            {error && (
              <div className="rounded-lg bg-red-900/50 border border-red-700 px-4 py-3 text-sm text-red-300">
                {error}
              </div>
            )}

            <div className="rounded-xl bg-slate-800 border border-slate-700 p-6 space-y-4">
              <h2 className="text-lg font-semibold text-white">Module Details</h2>

              <div>
                <label className="block text-sm text-slate-300">Title</label>
                <input
                  type="text"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  className="mt-1 w-full rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-sm text-white"
                  required
                />
              </div>

              <div>
                <label className="block text-sm text-slate-300">Description</label>
                <textarea
                  rows={3}
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  className="mt-1 w-full rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-sm text-white"
                  required
                />
              </div>

              <div>
                <label className="block text-sm text-slate-300">
                  Learning Objectives (one per line)
                </label>
                <textarea
                  rows={3}
                  value={objectivesText}
                  onChange={(e) => setObjectivesText(e.target.value)}
                  className="mt-1 w-full rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-sm text-white"
                  placeholder="Understand company security policies&#10;Complete workstation setup"
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 items-center">
                <div>
                  <label className="block text-sm text-slate-300">Passing Score (%)</label>
                  <input
                    type="number"
                    min={1}
                    max={100}
                    value={passingScore}
                    onChange={(e) => setPassingScore(e.target.value)}
                    className="mt-1 w-full rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-sm text-white"
                    required
                  />
                </div>

                <label className="flex items-center gap-2 text-sm text-slate-300 pt-5">
                  <input
                    type="checkbox"
                    checked={isPublished}
                    onChange={(e) => setIsPublished(e.target.checked)}
                    className="accent-sky-500"
                  />
                  Published
                </label>

                <label className="flex items-center gap-2 text-sm text-slate-300 pt-5">
                  <input
                    type="checkbox"
                    checked={isPublicToAll}
                    onChange={(e) => setIsPublicToAll(e.target.checked)}
                    className="accent-sky-500"
                  />
                  Available to all employees
                </label>
              </div>
            </div>

            <div className="rounded-xl bg-slate-800 border border-slate-700 p-6 space-y-4">
              <h2 className="text-lg font-semibold text-white">Stage 1: Theory Content</h2>
              <input
                type="text"
                value={theoryTitle}
                onChange={(e) => setTheoryTitle(e.target.value)}
                className="w-full rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-sm text-white"
                placeholder="Theory Title"
                required
              />
              <textarea
                rows={5}
                value={theoryContent}
                onChange={(e) => setTheoryContent(e.target.value)}
                className="w-full rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-sm text-white"
                placeholder="Enter theory reading material..."
                required
              />
            </div>

            <div className="rounded-xl bg-slate-800 border border-slate-700 p-6 space-y-4">
              <h2 className="text-lg font-semibold text-white">Stage 2: Hands-on Instructions</h2>
              <input
                type="text"
                value={handsOnTitle}
                onChange={(e) => setHandsOnTitle(e.target.value)}
                className="w-full rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-sm text-white"
                placeholder="Hands-on Title"
                required
              />
              <textarea
                rows={5}
                value={handsOnContent}
                onChange={(e) => setHandsOnContent(e.target.value)}
                className="w-full rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-sm text-white"
                placeholder="Enter step-by-step hands-on instructions..."
                required
              />
            </div>

            <div className="rounded-xl bg-slate-800 border border-slate-700 p-6 space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-lg font-semibold text-white">Stage 3: Quiz Management</h2>
                <label className="flex items-center gap-2 text-sm text-slate-300">
                  <input
                    type="checkbox"
                    checked={includeQuiz}
                    onChange={(e) => setIncludeQuiz(e.target.checked)}
                    className="accent-sky-500"
                  />
                  Include Quiz
                </label>
              </div>

              {includeQuiz && (
                <div className="space-y-5">
                  <div className="flex flex-wrap items-center gap-4">
                    <input
                      type="text"
                      value={quizTitle}
                      onChange={(e) => setQuizTitle(e.target.value)}
                      className="flex-1 rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-sm text-white"
                      placeholder="Quiz Title"
                      required
                    />
                    <label className="flex items-center gap-2 text-sm text-slate-300">
                      <input
                        type="checkbox"
                        checked={allowRetakes}
                        onChange={(e) => setAllowRetakes(e.target.checked)}
                        className="accent-sky-500"
                      />
                      Allow Retakes
                    </label>
                  </div>

                  {/* AI Adaptive Quiz Generation Controls */}
                  <div className="rounded-xl bg-slate-900/90 border border-indigo-700/60 p-4 space-y-4">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <h3 className="text-sm font-semibold text-indigo-300">
                          AI-Powered Adaptive Quiz Generator
                        </h3>
                        <p className="text-xs text-slate-400">
                          Generate questions grounded in Theory Content and Hands-on Instructions.
                        </p>
                      </div>
                      <span className="text-[11px] text-slate-300 bg-slate-800 border border-slate-700 px-2.5 py-1 rounded-full">
                        Difficulty: <strong className="capitalize">{aiDifficulty}</strong> &bull; Count: <strong>{aiQuestionCount}</strong>
                      </span>
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 items-end">
                      <div>
                        <label className="block text-xs text-slate-300">Difficulty</label>
                        <select
                          value={aiDifficulty}
                          onChange={(e) => setAiDifficulty(e.target.value)}
                          className="mt-1 w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-xs text-white"
                        >
                          <option value="easy">Easy</option>
                          <option value="medium">Medium</option>
                          <option value="hard">Hard</option>
                          <option value="mixed">Mixed</option>
                        </select>
                      </div>
                      <div>
                        <label className="block text-xs text-slate-300">Question Count</label>
                        <select
                          value={aiQuestionCount}
                          onChange={(e) => setAiQuestionCount(Number(e.target.value))}
                          className="mt-1 w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-xs text-white"
                        >
                          <option value={5}>5 Questions</option>
                          <option value={10}>10 Questions</option>
                          <option value={15}>15 Questions</option>
                        </select>
                      </div>
                      <button
                        type="button"
                        disabled={aiStatus === 'generating'}
                        onClick={handleGenerateWithAI}
                        className="rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 px-4 py-2 text-xs font-semibold text-white transition"
                      >
                        {aiStatus === 'generating'
                          ? 'Generating Quiz...'
                          : aiDraftQuestions.length > 0
                          ? 'Regenerate Quiz'
                          : 'Generate Quiz with AI'}
                      </button>
                    </div>

                    {aiMessage && (
                      <div
                        className={`rounded-lg border px-3 py-2 text-xs ${
                          aiStatus === 'error'
                            ? 'bg-red-950/60 border-red-700 text-red-300'
                            : aiStatus === 'empty'
                            ? 'bg-amber-950/60 border-amber-700 text-amber-300'
                            : 'bg-emerald-950/60 border-emerald-700 text-emerald-300'
                        }`}
                      >
                        {aiMessage}
                      </div>
                    )}

                    {/* Pending AI Draft Review */}
                    {aiDraftQuestions.length > 0 && (
                      <div className="space-y-3 pt-2 border-t border-slate-800">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span className="text-xs font-semibold text-amber-300">
                            Draft Awaiting HR Approval ({aiDraftQuestions.length} questions)
                          </span>
                          <button
                            type="button"
                            onClick={handleApproveDraft}
                            className="rounded-lg bg-emerald-600 hover:bg-emerald-500 px-3.5 py-1.5 text-xs font-semibold text-white"
                          >
                            Approve &amp; Publish Quiz
                          </button>
                        </div>

                        {aiDraftQuestions.map((dq, qIdx) => (
                          <div
                            key={qIdx}
                            className="rounded-lg bg-slate-950/80 border border-slate-700 p-4 space-y-2.5 text-xs"
                          >
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <div className="flex flex-wrap items-center gap-2">
                                <span className="font-semibold text-white">Draft Q{qIdx + 1}</span>
                                {dq.difficulty && (
                                  <span className="rounded bg-slate-800 px-2 py-0.5 text-[10px] capitalize text-sky-300">
                                    {dq.difficulty}
                                  </span>
                                )}
                                {dq.question_type && (
                                  <span className="rounded bg-slate-800 px-2 py-0.5 text-[10px] text-slate-300">
                                    {dq.question_type}
                                  </span>
                                )}
                                {dq.topic && (
                                  <span className="rounded bg-slate-800 px-2 py-0.5 text-[10px] text-emerald-300">
                                    {dq.topic}
                                  </span>
                                )}
                              </div>
                              <button
                                type="button"
                                onClick={() =>
                                  setAiDraftQuestions((prev) => prev.filter((_, i) => i !== qIdx))
                                }
                                className="text-red-400 hover:text-red-300"
                              >
                                Delete
                              </button>
                            </div>

                            <input
                              type="text"
                              value={dq.question_text}
                              onChange={(e) =>
                                updateDraftQuestion(qIdx, { question_text: e.target.value })
                              }
                              className="w-full rounded bg-slate-900 border border-slate-700 px-3 py-1.5 text-white"
                            />

                            <div className="space-y-1.5">
                              {dq.options?.map((opt, oIdx) => (
                                <div key={oIdx} className="flex items-center gap-2">
                                  <input
                                    type="radio"
                                    name={`draft-correct-${qIdx}`}
                                    checked={Boolean(opt.is_correct)}
                                    onChange={() => setDraftCorrectOption(qIdx, oIdx)}
                                    className="accent-emerald-500"
                                  />
                                  <input
                                    type="text"
                                    value={opt.option_text}
                                    onChange={(e) =>
                                      updateDraftOptionText(qIdx, oIdx, e.target.value)
                                    }
                                    className="flex-1 rounded bg-slate-900 border border-slate-700 px-2.5 py-1 text-slate-200"
                                  />
                                </div>
                              ))}
                            </div>

                            {dq.explanation && (
                              <p className="text-slate-400">Explanation: {dq.explanation}</p>
                            )}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  {questions.map((q, qIdx) => (
                    <div
                      key={qIdx}
                      className="rounded-lg bg-slate-900/80 border border-slate-700 p-4 space-y-3"
                    >
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-semibold text-slate-400">
                          Question {qIdx + 1}
                        </span>
                        {questions.length > 1 && (
                          <button
                            type="button"
                            onClick={() =>
                              setQuestions((prev) => prev.filter((_, i) => i !== qIdx))
                            }
                            className="text-xs text-red-400 hover:text-red-300"
                          >
                            Remove
                          </button>
                        )}
                      </div>

                      <input
                        type="text"
                        value={q.question_text}
                        onChange={(e) =>
                          updateQuestion(qIdx, { question_text: e.target.value })
                        }
                        className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-sm text-white"
                        placeholder="Question prompt"
                        required
                      />

                      <div className="space-y-2">
                        {q.options.map((opt, oIdx) => (
                          <div key={oIdx} className="flex items-center gap-2">
                            <input
                              type="radio"
                              name={`correct-${qIdx}`}
                              checked={opt.is_correct}
                              onChange={() => setCorrectOption(qIdx, oIdx)}
                              title="Mark as correct answer"
                              className="accent-emerald-500"
                            />
                            <input
                              type="text"
                              value={opt.option_text}
                              onChange={(e) =>
                                updateOptionText(qIdx, oIdx, e.target.value)
                              }
                              className="flex-1 rounded-lg bg-slate-950 border border-slate-700 px-3 py-1.5 text-xs text-white"
                              placeholder={`Option ${oIdx + 1}`}
                              required
                            />
                          </div>
                        ))}
                        <button
                          type="button"
                          onClick={() => addOption(qIdx)}
                          className="text-xs text-sky-400 hover:text-sky-300"
                        >
                          + Add Option
                        </button>
                      </div>

                      <input
                        type="text"
                        value={q.explanation}
                        onChange={(e) =>
                          updateQuestion(qIdx, { explanation: e.target.value })
                        }
                        className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-1.5 text-xs text-slate-200"
                        placeholder="Feedback explanation (optional)"
                      />
                    </div>
                  ))}

                  <button
                    type="button"
                    onClick={() =>
                      setQuestions((prev) => [...prev, emptyQuestion(prev.length + 1)])
                    }
                    className="rounded-lg bg-slate-700 hover:bg-slate-600 px-3 py-1.5 text-xs font-medium text-white"
                  >
                    + Add Question
                  </button>
                </div>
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
                disabled={submitting}
                className="rounded-lg bg-sky-600 hover:bg-sky-500 disabled:opacity-50 px-6 py-2.5 text-sm font-semibold text-white"
              >
                {submitting ? 'Saving...' : isEdit ? 'Update Module' : 'Create Module'}
              </button>
            </div>
          </form>
        )}
      </main>
    </div>
  )
}

export default HRModuleFormPage
