import { useState } from 'react'
import { Link } from 'react-router-dom'
import { ChevronDownIcon, DocumentIcon } from './Icons'

function SourcesList({ sources = [], onNavigate = null, idPrefix = 'src' }) {
  const [expandedKeys, setExpandedKeys] = useState({})

  const toggleKey = (key) => {
    setExpandedKeys((prev) => ({ ...prev, [key]: !prev[key] }))
  }

  return (
    <div className="pt-2 border-t border-slate-800 space-y-1.5">
      <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
        Sources{sources.length > 0 ? ` (${sources.length})` : ''}
      </p>

      {sources.length > 0 ? (
        <div className="space-y-1.5">
          {sources.map((src, sIdx) => {
            const key = `${idPrefix}-${src.source_type || 'doc'}-${src.source_id || sIdx}-${src.section || src.chunk_index || sIdx}`
            const panelId = `${key}-details`
            const isExpanded = Boolean(expandedKeys[key])
            const displayTitle = src.title || src.source_id || 'Document'
            const categoryLabel = src.category || null

            const metaItems = [
              categoryLabel ? { label: 'Category', value: categoryLabel } : null,
              src.section ? { label: 'Section', value: src.section } : null,
              src.page_number != null ? { label: 'Page', value: `Page ${src.page_number}` } : null,
              src.reference ? { label: 'Reference', value: src.reference } : null,
            ].filter(Boolean)

            return (
              <div
                key={key}
                className="rounded-lg bg-slate-800/70 border border-slate-700/70 overflow-hidden"
              >
                <button
                  type="button"
                  onClick={() => toggleKey(key)}
                  aria-expanded={isExpanded}
                  aria-controls={panelId}
                  className="w-full flex items-center justify-between gap-2 px-2.5 py-2 text-left hover:bg-slate-800 transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-sky-500"
                >
                  <span className="flex items-center gap-2 min-w-0">
                    <DocumentIcon className="w-3.5 h-3.5 text-sky-400 shrink-0" />
                    <span className="text-xs font-medium text-slate-100 truncate">
                      {displayTitle}
                    </span>
                    {categoryLabel && (
                      <span className="hidden sm:inline-block shrink-0 rounded bg-slate-900/80 border border-slate-700 px-1.5 py-0.5 text-[10px] text-slate-400">
                        {categoryLabel}
                      </span>
                    )}
                  </span>
                  <ChevronDownIcon
                    className={`w-3.5 h-3.5 text-slate-400 shrink-0 transition-transform duration-150 ${
                      isExpanded ? 'rotate-180' : ''
                    }`}
                  />
                </button>

                {isExpanded && (
                  <div
                    id={panelId}
                    className="px-3 pb-2.5 pt-2 border-t border-slate-700/60 bg-slate-900/50 space-y-1.5 text-xs"
                  >
                    <p className="font-semibold text-white">{displayTitle}</p>
                    {metaItems.length > 0 && (
                      <div className="flex flex-wrap gap-x-3 gap-y-1 text-[11px] text-slate-400">
                        {metaItems.map((m) => (
                          <span key={m.label}>
                            <span className="text-slate-500">{m.label}:</span> {m.value}
                          </span>
                        ))}
                      </div>
                    )}
                    {src.excerpt && (
                      <p className="text-[11px] text-slate-300 leading-relaxed whitespace-pre-wrap">
                        {src.excerpt}
                      </p>
                    )}
                    {src.module_id && (
                      <Link
                        to={`/learning/modules/${src.module_id}`}
                        onClick={() => onNavigate?.()}
                        className="inline-block pt-0.5 text-[11px] text-sky-400 hover:text-sky-300 font-medium"
                      >
                        Open Learning Module &rarr;
                      </Link>
                    )}
                  </div>
                )}
              </div>
            )
          })}
        </div>
      ) : (
        <p className="text-[11px] text-slate-400 italic">
          No supporting documents were found in the available knowledge base.
        </p>
      )}
    </div>
  )
}

export default SourcesList
