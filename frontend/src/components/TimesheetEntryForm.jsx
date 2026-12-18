import { useState } from 'react'

function TimesheetEntryForm({ initialEntry = null, onSubmit, onCancel, submitting }) {
  const [moduleOrProject, setModuleOrProject] = useState(
    initialEntry?.module_or_project || ''
  )
  const [taskTitle, setTaskTitle] = useState(initialEntry?.task_title || '')
  const [taskDescription, setTaskDescription] = useState(
    initialEntry?.task_description || ''
  )
  const [hours, setHours] = useState(initialEntry ? initialEntry.hours_part : 1)
  const [minutes, setMinutes] = useState(initialEntry ? initialEntry.minutes_part : 0)
  const [localError, setLocalError] = useState('')

  const handleSubmit = (e) => {
    e.preventDefault()
    setLocalError('')
    const h = Number(hours) || 0
    const m = Number(minutes) || 0
    if (h * 60 + m <= 0) {
      setLocalError('Time spent must be greater than 0 minutes.')
      return
    }
    onSubmit({
      module_or_project: moduleOrProject.trim(),
      task_title: taskTitle.trim(),
      task_description: taskDescription.trim(),
      hours: h,
      minutes: m,
    })
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      {localError && (
        <div className="rounded-lg bg-red-900/50 border border-red-700 px-3 py-2 text-xs text-red-300">
          {localError}
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div>
          <label className="block text-xs text-slate-300">Module / Project</label>
          <input
            type="text"
            value={moduleOrProject}
            onChange={(e) => setModuleOrProject(e.target.value)}
            className="mt-1 w-full rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-sm text-white"
            placeholder="e.g., Learning / SeaGuide Backend"
            required
          />
        </div>
        <div>
          <label className="block text-xs text-slate-300">Task Title</label>
          <input
            type="text"
            value={taskTitle}
            onChange={(e) => setTaskTitle(e.target.value)}
            className="mt-1 w-full rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-sm text-white"
            placeholder="e.g., Implemented API endpoints"
            required
          />
        </div>
      </div>

      <div>
        <label className="block text-xs text-slate-300">Task Description</label>
        <textarea
          rows={3}
          value={taskDescription}
          onChange={(e) => setTaskDescription(e.target.value)}
          className="mt-1 w-full rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-sm text-white"
          placeholder="Describe the work completed..."
          required
        />
      </div>

      <div className="grid grid-cols-2 gap-4 max-w-xs">
        <div>
          <label className="block text-xs text-slate-300">Hours</label>
          <input
            type="number"
            min={0}
            max={24}
            value={hours}
            onChange={(e) => setHours(e.target.value)}
            className="mt-1 w-full rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-sm text-white"
          />
        </div>
        <div>
          <label className="block text-xs text-slate-300">Minutes</label>
          <input
            type="number"
            min={0}
            max={59}
            value={minutes}
            onChange={(e) => setMinutes(e.target.value)}
            className="mt-1 w-full rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-sm text-white"
          />
        </div>
      </div>

      <div className="flex items-center gap-3">
        <button
          type="submit"
          disabled={submitting}
          className="rounded-lg bg-sky-600 hover:bg-sky-500 disabled:opacity-50 px-4 py-2 text-xs font-semibold text-white transition"
        >
          {submitting ? 'Saving...' : initialEntry ? 'Update Entry' : 'Add Entry'}
        </button>
        {onCancel && (
          <button
            type="button"
            onClick={onCancel}
            className="rounded-lg bg-slate-700 hover:bg-slate-600 px-4 py-2 text-xs font-medium text-white transition"
          >
            Cancel
          </button>
        )}
      </div>
    </form>
  )
}

export default TimesheetEntryForm
