import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import Navbar from '../components/Navbar'
import {
  approveAIQuizDraft,
  deleteKnowledgeDocument,
  fetchAIQuizDrafts,
  fetchKnowledgeDocumentDetail,
  fetchKnowledgeDocuments,
  generateAIQuizDraft,
  reindexKnowledgeDocument,
  rejectAIQuizDraft,
  syncRAGKnowledgeBase,
  updateKnowledgeDocument,
  uploadKnowledgeDocument,
} from '../services/aiService'

const DOCUMENT_CATEGORIES = [
  'Company Overview',
  'Services and Business Information',
  'Organizational Structure',
  'Employee Responsibilities',
  'Onboarding Guidelines',
  'Company Policies',
  'HR Policy',
  'Training and Learning Guidelines',
  'General',
]
import { fetchHRModules } from '../services/learningService'

function HRAIQuizDraftsPage() {
  const [modules, setModules] = useState([])
  const [drafts, setDrafts] = useState([])
  const [documents, setDocuments] = useState([])
  const [moduleId, setModuleId] = useState('')
  const [questionCount, setQuestionCount] = useState(3)
  const [difficulty, setDifficulty] = useState('medium')
  const [docSourceId, setDocSourceId] = useState('')
  const [docTitle, setDocTitle] = useState('')
  const [docCategory, setDocCategory] = useState('Company Overview')
  const [docFile, setDocFile] = useState(null)
  const [docApproved, setDocApproved] = useState(true)
  const [docOverwrite, setDocOverwrite] = useState(false)
  const [docRoles, setDocRoles] = useState(['Employee', 'HR', 'Admin'])
  const [reviewDoc, setReviewDoc] = useState(null)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [feedback, setFeedback] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    Promise.all([fetchHRModules(), fetchAIQuizDrafts(), fetchKnowledgeDocuments().catch(() => [])])
      .then(([modData, draftData, docData]) => {
        if (!active) return
        setModules(modData)
        if (modData.length > 0) setModuleId(String(modData[0].id))
        setDrafts(draftData)
        setDocuments(docData || [])
      })
      .catch((err) => {
        if (active) setError(err?.response?.data?.detail || 'Failed to load AI Quiz data.')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  const reloadDrafts = async () => {
    const data = await fetchAIQuizDrafts()
    setDrafts(data)
  }

  const reloadDocuments = async () => {
    const data = await fetchKnowledgeDocuments()
    setDocuments(data)
  }

  const handleToggleRole = (role) => {
    setDocRoles((prev) =>
      prev.includes(role) ? prev.filter((r) => r !== role) : [...prev, role]
    )
  }

  const handleUploadDocument = async (e) => {
    e.preventDefault()
    if (!docFile || !docSourceId.trim() || !docTitle.trim()) {
      setError('Please provide a source ID, title, and document file.')
      return
    }
    if (docRoles.length === 0) {
      setError('Select at least one allowed role.')
      return
    }
    setBusy(true)
    setError('')
    setFeedback('')
    try {
      const formData = new FormData()
      formData.append('file', docFile)
      formData.append('source_id', docSourceId.trim())
      formData.append('title', docTitle.trim())
      formData.append('category', docCategory.trim() || 'HR Policy')
      formData.append('is_approved', String(docApproved))
      formData.append('allowed_roles', docRoles.join(','))
      formData.append('overwrite', String(docOverwrite))
      const saved = await uploadKnowledgeDocument(formData)
      await reloadDocuments()
      setDocSourceId('')
      setDocTitle('')
      setDocFile(null)
      setFeedback(
        `Uploaded "${saved.title}" (${saved.indexed_chunks} chunk(s), status: ${saved.indexing_status}).`
      )
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to upload knowledge document.')
    } finally {
      setBusy(false)
    }
  }

  const handleReindexDocument = async (sourceId) => {
    setBusy(true)
    setError('')
    setFeedback('')
    try {
      const updated = await reindexKnowledgeDocument(sourceId)
      await reloadDocuments()
      setFeedback(
        `Re-indexed "${updated.title}" (${updated.indexed_chunks} chunk(s), status: ${updated.indexing_status}).`
      )
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to re-index document.')
    } finally {
      setBusy(false)
    }
  }

  const handleDeleteDocument = async (sourceId) => {
    setBusy(true)
    setError('')
    setFeedback('')
    try {
      await deleteKnowledgeDocument(sourceId)
      if (reviewDoc?.source_id === sourceId) {
        setReviewDoc(null)
      }
      await reloadDocuments()
      setFeedback(`Removed document "${sourceId}" from knowledge base.`)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to delete document.')
    } finally {
      setBusy(false)
    }
  }

  const handleToggleApproval = async (doc) => {
    setBusy(true)
    setError('')
    setFeedback('')
    try {
      const updated = await updateKnowledgeDocument(doc.source_id, {
        is_approved: !doc.is_approved,
      })
      await reloadDocuments()
      setFeedback(
        updated.is_approved
          ? `Approved and indexed "${updated.title}" (${updated.indexed_chunks} chunk(s)).`
          : `Unapproved "${updated.title}" and removed it from the active search index.`
      )
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to update document approval status.')
    } finally {
      setBusy(false)
    }
  }

  const handleReviewDocument = async (sourceId) => {
    if (reviewDoc?.source_id === sourceId) {
      setReviewDoc(null)
      return
    }
    setBusy(true)
    setError('')
    try {
      const detail = await fetchKnowledgeDocumentDetail(sourceId)
      setReviewDoc(detail)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to load document content for review.')
    } finally {
      setBusy(false)
    }
  }

  const handleSyncRAG = async () => {
    setBusy(true)
    setError('')
    setFeedback('')
    try {
      const res = await syncRAGKnowledgeBase()
      await reloadDocuments()
      const docCount = res.indexed_documents ?? 0
      const docChunks = res.document_chunks ?? 0
      setFeedback(
        `Synced ${res.indexed_modules} learning module(s) (${res.total_chunks} chunks) and ${docCount} policy document(s) (${docChunks} chunks) into ChromaDB.`
      )
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to sync RAG knowledge base.')
    } finally {
      setBusy(false)
    }
  }

  const handleGenerate = async (e) => {
    e.preventDefault()
    if (!moduleId) return
    setBusy(true)
    setError('')
    setFeedback('')
    try {
      await generateAIQuizDraft({ moduleId, questionCount, difficulty })
      await reloadDrafts()
      setFeedback('AI quiz draft generated and saved for HR review.')
    } catch (err) {
      setError(err?.response?.data?.detail || 'Quiz generation failed.')
    } finally {
      setBusy(false)
    }
  }

  const handleApprove = async (draftId) => {
    setBusy(true)
    setError('')
    setFeedback('')
    try {
      await approveAIQuizDraft(draftId, 'Approved via HR AI Quiz Review')
      await reloadDrafts()
      setFeedback('Draft approved and published to the module quiz.')
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to approve draft.')
    } finally {
      setBusy(false)
    }
  }

  const handleReject = async (draftId) => {
    setBusy(true)
    setError('')
    setFeedback('')
    try {
      await rejectAIQuizDraft(draftId, 'Rejected by HR reviewer')
      await reloadDrafts()
      setFeedback('Draft rejected.')
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to reject draft.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="min-h-screen bg-slate-900 text-slate-100">
      <Navbar />
      <main className="max-w-5xl mx-auto px-4 py-8 space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <Link to="/hr/learning" className="text-sm text-sky-400 hover:text-sky-300">
              &larr; Back to HR Learning
            </Link>
            <h1 className="mt-2 text-2xl font-bold text-white">HR AI Quiz Generator &amp; RAG Sync</h1>
          </div>
          <button
            type="button"
            disabled={busy}
            onClick={handleSyncRAG}
            className="rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 px-4 py-2 text-xs font-semibold text-white transition"
          >
            Sync Knowledge Base to ChromaDB
          </button>
        </div>

        {feedback && (
          <div className="rounded-lg bg-emerald-900/50 border border-emerald-700 px-4 py-3 text-sm text-emerald-300">
            {feedback}
          </div>
        )}

        {error && (
          <div className="rounded-lg bg-red-900/50 border border-red-700 px-4 py-3 text-sm text-red-300">
            {error}
          </div>
        )}

        <section className="rounded-xl bg-slate-800 border border-slate-700 p-6 space-y-4">
          <div>
            <h2 className="text-lg font-semibold text-white">Knowledge Base Documents (HR &amp; Policy Ingestion)</h2>
            <p className="text-xs text-slate-400">
              Upload approved HR policies or onboarding documents (.md, .txt, .csv, .json, .pdf) to index them into ChromaDB for AI Assistance.
            </p>
          </div>

          <form onSubmit={handleUploadDocument} className="grid grid-cols-1 sm:grid-cols-3 gap-4 items-end">
            <div>
              <label className="block text-xs text-slate-300">Source ID</label>
              <input
                type="text"
                value={docSourceId}
                onChange={(e) => setDocSourceId(e.target.value)}
                placeholder="e.g., hr-leave-policy"
                className="mt-1 w-full rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-xs text-white"
                required
              />
            </div>
            <div>
              <label className="block text-xs text-slate-300">Document Title</label>
              <input
                type="text"
                value={docTitle}
                onChange={(e) => setDocTitle(e.target.value)}
                placeholder="e.g., Employee Leave Policy"
                className="mt-1 w-full rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-xs text-white"
                required
              />
            </div>
            <div>
              <label className="block text-xs text-slate-300">Category</label>
              <select
                value={docCategory}
                onChange={(e) => setDocCategory(e.target.value)}
                className="mt-1 w-full rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-xs text-white"
              >
                {DOCUMENT_CATEGORIES.map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs text-slate-300">Document File</label>
              <input
                type="file"
                accept=".md,.markdown,.txt,.csv,.json,.pdf"
                onChange={(e) => setDocFile(e.target.files?.[0] || null)}
                className="mt-1 w-full text-xs text-slate-300 file:mr-3 file:rounded-lg file:border-0 file:bg-slate-700 file:px-3 file:py-1.5 file:text-xs file:font-medium file:text-white hover:file:bg-slate-600"
                required
              />
            </div>
            <div className="space-y-1">
              <span className="block text-xs text-slate-300">Allowed Roles</span>
              <div className="flex flex-wrap gap-3 text-xs text-slate-200">
                {['Employee', 'HR', 'Admin'].map((role) => (
                  <label key={role} className="inline-flex items-center gap-1.5">
                    <input
                      type="checkbox"
                      checked={docRoles.includes(role)}
                      onChange={() => handleToggleRole(role)}
                    />
                    {role}
                  </label>
                ))}
              </div>
            </div>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex flex-wrap gap-3 text-xs text-slate-300">
                <label className="inline-flex items-center gap-1.5">
                  <input
                    type="checkbox"
                    checked={docApproved}
                    onChange={(e) => setDocApproved(e.target.checked)}
                  />
                  Approved
                </label>
                <label className="inline-flex items-center gap-1.5">
                  <input
                    type="checkbox"
                    checked={docOverwrite}
                    onChange={(e) => setDocOverwrite(e.target.checked)}
                  />
                  Overwrite
                </label>
              </div>
              <button
                type="submit"
                disabled={busy}
                className="rounded-lg bg-sky-600 hover:bg-sky-500 disabled:opacity-50 px-4 py-2 text-xs font-semibold text-white transition"
              >
                Upload &amp; Index
              </button>
            </div>
          </form>

          {documents.length > 0 ? (
            <div className="space-y-2 pt-2 border-t border-slate-700">
              {documents.map((doc) => (
                <div
                  key={doc.source_id}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-lg bg-slate-900/80 border border-slate-700 px-4 py-3 text-xs"
                >
                  <div className="space-y-0.5">
                    <p className="font-semibold text-white">
                      {doc.title}{' '}
                      <span className="text-slate-400 font-normal">({doc.source_id})</span>
                    </p>
                    <p className="text-slate-400">
                      {doc.category} &bull; {doc.indexed_chunks} chunk(s) &bull; Roles:{' '}
                      {doc.allowed_roles?.join(', ')} &bull; Status:{' '}
                      <span
                        className={
                          doc.indexing_status === 'indexed'
                            ? 'text-emerald-300'
                            : doc.indexing_status === 'failed'
                            ? 'text-red-300'
                            : 'text-amber-300'
                        }
                      >
                        {doc.indexing_status}
                      </span>
                      {!doc.is_approved ? ' (Unapproved)' : ''}
                    </p>
                    {doc.indexing_error && (
                      <p className="text-red-300">Error: {doc.indexing_error}</p>
                    )}
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => handleReviewDocument(doc.source_id)}
                      className="rounded-lg bg-slate-700 hover:bg-slate-600 disabled:opacity-50 px-3 py-1.5 text-xs font-medium text-white"
                    >
                      {reviewDoc?.source_id === doc.source_id ? 'Hide Review' : 'Review'}
                    </button>
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => handleToggleApproval(doc)}
                      className={`rounded-lg disabled:opacity-50 px-3 py-1.5 text-xs font-medium text-white ${
                        doc.is_approved
                          ? 'bg-amber-600 hover:bg-amber-500'
                          : 'bg-emerald-600 hover:bg-emerald-500'
                      }`}
                    >
                      {doc.is_approved ? 'Unapprove' : 'Approve & Index'}
                    </button>
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => handleReindexDocument(doc.source_id)}
                      className="rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 px-3 py-1.5 text-xs font-medium text-white"
                    >
                      Re-index
                    </button>
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => handleDeleteDocument(doc.source_id)}
                      className="rounded-lg bg-red-600 hover:bg-red-500 disabled:opacity-50 px-3 py-1.5 text-xs font-medium text-white"
                    >
                      Delete
                    </button>
                  </div>
                </div>
              ))}
              {reviewDoc && (
                <div className="rounded-lg bg-slate-950 border border-slate-700 p-4 space-y-2 text-xs">
                  <div className="flex items-center justify-between gap-2">
                    <p className="font-semibold text-white">
                      Reviewing: {reviewDoc.title} ({reviewDoc.source_id})
                    </p>
                    <button
                      type="button"
                      onClick={() => setReviewDoc(null)}
                      className="text-slate-400 hover:text-white"
                    >
                      Close
                    </button>
                  </div>
                  <pre className="whitespace-pre-wrap text-slate-300 max-h-60 overflow-y-auto font-sans leading-relaxed">
                    {reviewDoc.content}
                  </pre>
                </div>
              )}
            </div>
          ) : (
            <p className="text-xs text-slate-400 italic">
              No organizational policy documents uploaded yet.
            </p>
          )}
        </section>

        <form
          onSubmit={handleGenerate}
          className="rounded-xl bg-slate-800 border border-slate-700 p-6 grid grid-cols-1 sm:grid-cols-4 gap-4 items-end"
        >
          <div className="sm:col-span-2">
            <label className="block text-xs text-slate-300">Learning Module</label>
            <select
              value={moduleId}
              onChange={(e) => setModuleId(e.target.value)}
              className="mt-1 w-full rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-xs text-white"
              required
            >
              {modules.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.title}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs text-slate-300">Questions</label>
            <input
              type="number"
              min={1}
              max={10}
              value={questionCount}
              onChange={(e) => setQuestionCount(e.target.value)}
              className="mt-1 w-full rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-xs text-white"
            />
          </div>
          <div>
            <label className="block text-xs text-slate-300">Difficulty</label>
            <select
              value={difficulty}
              onChange={(e) => setDifficulty(e.target.value)}
              className="mt-1 w-full rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-xs text-white"
            >
              <option value="easy">Easy</option>
              <option value="medium">Medium</option>
              <option value="hard">Hard</option>
            </select>
          </div>
          <div className="sm:col-span-4 flex justify-end">
            <button
              type="submit"
              disabled={busy || modules.length === 0}
              className="rounded-lg bg-sky-600 hover:bg-sky-500 disabled:opacity-50 px-5 py-2 text-xs font-semibold text-white transition"
            >
              {busy ? 'Generating...' : 'Generate Quiz Draft'}
            </button>
          </div>
        </form>

        {loading ? (
          <div className="text-slate-300">Loading quiz drafts...</div>
        ) : drafts.length === 0 ? (
          <div className="rounded-xl bg-slate-800 border border-slate-700 p-6 text-sm text-slate-400">
            No AI quiz drafts generated yet.
          </div>
        ) : (
          <div className="space-y-4">
            {drafts.map((draft) => (
              <div
                key={draft.id}
                className="rounded-xl bg-slate-800 border border-slate-700 p-6 space-y-4"
              >
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <h2 className="text-lg font-semibold text-white">{draft.title}</h2>
                    <p className="text-xs text-slate-400">
                      Module #{draft.module_id} &bull; {draft.question_count} questions &bull;{' '}
                      Difficulty: {draft.difficulty}
                    </p>
                  </div>
                  <span
                    className={`rounded-full px-3 py-1 text-xs font-semibold ${
                      draft.status === 'Approved'
                        ? 'bg-emerald-900/60 text-emerald-300'
                        : draft.status === 'Rejected'
                        ? 'bg-red-900/60 text-red-300'
                        : 'bg-amber-900/60 text-amber-300'
                    }`}
                  >
                    {draft.status}
                  </span>
                </div>

                <div className="space-y-3">
                  {draft.questions_json.map((q, idx) => (
                    <div
                      key={idx}
                      className="rounded-lg bg-slate-900/80 border border-slate-700 p-4 space-y-1 text-xs"
                    >
                      <p className="font-semibold text-white">
                        {idx + 1}. {q.question_text}
                      </p>
                      <ul className="list-disc list-inside text-slate-300">
                        {q.options?.map((opt, oIdx) => (
                          <li
                            key={oIdx}
                            className={opt.is_correct ? 'text-emerald-300 font-medium' : ''}
                          >
                            {opt.option_text} {opt.is_correct ? '(Correct)' : ''}
                          </li>
                        ))}
                      </ul>
                      {q.explanation && (
                        <p className="text-slate-400 pt-1">Explanation: {q.explanation}</p>
                      )}
                    </div>
                  ))}
                </div>

                {draft.status === 'Pending' && (
                  <div className="flex items-center gap-3 pt-2">
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => handleApprove(draft.id)}
                      className="rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 px-4 py-2 text-xs font-semibold text-white"
                    >
                      Approve &amp; Publish Quiz
                    </button>
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => handleReject(draft.id)}
                      className="rounded-lg bg-red-600 hover:bg-red-500 disabled:opacity-50 px-4 py-2 text-xs font-semibold text-white"
                    >
                      Reject Draft
                    </button>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  )
}

export default HRAIQuizDraftsPage
