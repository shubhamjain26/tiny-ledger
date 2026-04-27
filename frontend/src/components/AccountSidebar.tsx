import { useState } from 'react'
import { useAccounts } from '../hooks/useAccounts'
import { AccountItem } from './AccountItem'
import { NewAccountForm } from './NewAccountForm'

interface Props {
  selectedId: string | null
  onSelect: (id: string) => void
}

export function AccountSidebar({ selectedId, onSelect }: Props) {
  const [showForm, setShowForm] = useState(false)
  const { accounts, isLoading, error, hasMore, loadMore, invalidate } = useAccounts()

  return (
    <div className="w-56 bg-slate-800 border-r border-slate-700 flex flex-col flex-shrink-0">
      <div className="px-4 py-3 border-b border-slate-700 flex items-center justify-between">
        <span className="text-purple-400 font-bold text-sm">Tiny Ledger</span>
        <button
          onClick={() => setShowForm((v) => !v)}
          className="bg-purple-700 hover:bg-purple-600 text-white text-xs px-2 py-1 rounded"
        >
          + New
        </button>
      </div>

      {showForm && (
        <NewAccountForm onDone={() => { setShowForm(false); invalidate() }} />
      )}

      <p className="px-4 pt-3 pb-1 text-xs text-slate-500 uppercase tracking-wider">Accounts</p>

      <div className="flex-1 overflow-y-auto">
        {isLoading && (
          <p className="px-4 py-2 text-xs text-slate-500">Loading…</p>
        )}
        {error && (
          <p className="px-4 py-2 text-xs text-red-400">Failed to load accounts.</p>
        )}
        {!isLoading && !error && accounts.length === 0 && (
          <p className="px-4 py-2 text-xs text-slate-500">No accounts yet.</p>
        )}
        {accounts.map((account) => (
          <AccountItem
            key={account.id}
            account={account}
            selected={account.id === selectedId}
            onClick={() => onSelect(account.id)}
          />
        ))}
        {hasMore && (
          <button
            onClick={loadMore}
            className="text-center text-xs text-purple-400 border border-purple-800 rounded mx-3 my-2 py-1.5 hover:bg-purple-900/30"
            style={{ width: 'calc(100% - 24px)' }}
          >
            Load more
          </button>
        )}
      </div>
    </div>
  )
}
