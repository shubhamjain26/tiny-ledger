import { useState } from 'react'
import { AccountSidebar } from './components/AccountSidebar'
import { AccountDetail } from './components/AccountDetail'
import { EmptyState } from './components/EmptyState'
import { DebugPanel } from './components/DebugPanel'

export default function App() {
  const [selectedId, setSelectedId] = useState<string | null>(null)

  return (
    <div className="h-screen bg-slate-950 text-slate-100 flex flex-col overflow-hidden">
      <div className="flex flex-1 overflow-hidden">
        <AccountSidebar selectedId={selectedId} onSelect={setSelectedId} />
        <main className="flex-1 flex overflow-hidden">
          {selectedId ? (
            <AccountDetail accountId={selectedId} onNotFound={() => setSelectedId(null)} />
          ) : (
            <EmptyState />
          )}
        </main>
      </div>
      <DebugPanel />
    </div>
  )
}
