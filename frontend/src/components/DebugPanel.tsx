import { useState } from 'react'
import { useDebugLog } from '../context/DebugContext'
import type { ApiLogEntry } from '../context/debugBus'

function statusColor(status: number) {
  if (status >= 400) return 'text-red-400'
  if (status >= 300) return 'text-yellow-400'
  return 'text-emerald-400'
}

function MethodBadge({ method }: { method: string }) {
  const colors: Record<string, string> = {
    GET: 'bg-blue-900 text-blue-300',
    POST: 'bg-yellow-900 text-yellow-300',
    PUT: 'bg-orange-900 text-orange-300',
    DELETE: 'bg-red-900 text-red-300',
  }
  return (
    <span className={`text-xs px-1.5 py-0.5 rounded font-mono ${colors[method] ?? 'bg-slate-700 text-slate-300'}`}>
      {method}
    </span>
  )
}

function LogRow({ entry }: { entry: ApiLogEntry }) {
  const [expanded, setExpanded] = useState(false)
  const path = entry.url.replace(/^https?:\/\/[^/]+/, '')

  return (
    <div
      className="border-b border-slate-800 cursor-pointer hover:bg-slate-800/50"
      onClick={() => setExpanded((v) => !v)}
    >
      <div className="flex items-center gap-2 px-3 py-1.5 text-xs font-mono">
        <MethodBadge method={entry.method} />
        <span className="flex-1 text-slate-300 truncate">{path}</span>
        <span className={statusColor(entry.status)}>{entry.status}</span>
        <span className="text-slate-600">{entry.latencyMs}ms</span>
      </div>
      {expanded && (
        <div className="px-3 pb-2 space-y-2">
          {entry.requestHeaders && Object.keys(entry.requestHeaders).length > 0 && (
            <div>
              <p className="text-xs text-slate-500 mb-1">Request headers</p>
              <div className="bg-slate-900 rounded p-2 space-y-0.5">
                {Object.entries(entry.requestHeaders).map(([k, v]) => (
                  <div key={k} className="flex gap-2 font-mono text-xs">
                    <span className="text-purple-400 flex-shrink-0">{k}:</span>
                    <span className="text-slate-300 break-all">{v}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
          <div className="grid grid-cols-2 gap-2">
            {entry.requestBody !== undefined && (
              <div>
                <p className="text-xs text-slate-500 mb-1">Request body</p>
                <pre className="text-xs bg-slate-900 rounded p-2 text-slate-300 overflow-auto max-h-32">
                  {JSON.stringify(entry.requestBody, null, 2)}
                </pre>
              </div>
            )}
            <div className={entry.requestBody === undefined ? 'col-span-2' : ''}>
              <p className="text-xs text-slate-500 mb-1">Response</p>
              <pre className="text-xs bg-slate-900 rounded p-2 text-slate-300 overflow-auto max-h-32">
                {JSON.stringify(entry.responseBody, null, 2)}
              </pre>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

function BugIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M8 2l1.5 1.5" /><path d="M14.5 3.5L16 2" />
      <path d="M9 9a3 3 0 0 1 6 0v5a3 3 0 0 1-6 0z" />
      <path d="M6.5 9.5H4" /><path d="M20 9.5h-2.5" />
      <path d="M6.5 14H4" /><path d="M20 14h-2.5" />
      <path d="M9 18.5c0 1.5.5 3 3 3s3-1.5 3-3" />
    </svg>
  )
}

export function DebugPanel() {
  const { entries, clear, enabled, setEnabled } = useDebugLog()

  return (
    <>
      {/* Toggle button — always visible in bottom-right corner */}
      <button
        onClick={() => setEnabled(!enabled)}
        title="Toggle API debug panel (Ctrl+Shift+D)"
        className={`fixed bottom-3 right-3 z-50 w-8 h-8 rounded-full flex items-center justify-center shadow-lg transition-colors ${
          enabled
            ? 'bg-purple-600 text-white'
            : 'bg-slate-700 text-slate-400 hover:bg-slate-600 hover:text-white'
        }`}
      >
        <BugIcon />
      </button>

      {/* Debug drawer */}
      {enabled && (
        <div className="fixed bottom-0 left-0 right-0 h-48 bg-slate-900 border-t-2 border-purple-700 z-40 flex flex-col">
          <div className="flex items-center justify-between px-3 py-1 border-b border-slate-700 flex-shrink-0">
            <span className="text-purple-400 text-xs font-semibold tracking-wider">▶ API LOG</span>
            <div className="flex items-center gap-3">
              <span className="text-slate-500 text-xs">{entries.length} calls</span>
              <button onClick={clear} className="text-slate-500 hover:text-slate-300 text-xs">
                Clear
              </button>
            </div>
          </div>
          <div className="flex-1 overflow-y-auto">
            {entries.length === 0 && (
              <p className="text-xs text-slate-600 px-3 py-2">No API calls yet.</p>
            )}
            {entries.map((entry) => (
              <LogRow key={entry.id} entry={entry} />
            ))}
          </div>
        </div>
      )}
    </>
  )
}
