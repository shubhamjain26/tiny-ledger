import { useEffect } from 'react'
import { ApiError } from '../api/client'
import { useAccount } from '../hooks/useAccount'
import { MovementForm } from './MovementForm'
import { TransactionList } from './TransactionList'

interface Props {
  accountId: string
  onNotFound: () => void
}

export function AccountDetail({ accountId, onNotFound }: Props) {
  const { data: account, isLoading, error } = useAccount(accountId)

  useEffect(() => {
    if (error instanceof ApiError && error.status === 404) {
      onNotFound()
    }
  }, [error, onNotFound])

  if (isLoading) {
    return <div className="flex-1 p-6 text-slate-500 text-sm">Loading…</div>
  }

  if (error) {
    const is404 = error instanceof ApiError && error.status === 404
    if (is404) return null
    return (
      <div className="flex-1 p-6">
        <div className="bg-red-900/30 border border-red-700 rounded p-3 text-red-400 text-sm">
          Failed to load account.
        </div>
      </div>
    )
  }

  if (!account) return null

  return (
    <div className="flex-1 flex flex-col overflow-hidden">
      <div className="px-6 py-4 border-b border-slate-700 bg-slate-800">
        <div className="flex items-start justify-between">
          <div>
            <h2 className="text-base font-bold text-white">{account.name}</h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Created {new Date(account.created_at).toLocaleDateString()}
            </p>
          </div>
          <div className="text-right">
            <p className="text-2xl font-bold text-emerald-400">${account.balance}</p>
            <p className="text-xs text-slate-500">Balance as of now</p>
          </div>
        </div>
        <div className="grid grid-cols-2 gap-3 mt-4">
          <MovementForm accountId={accountId} type="deposit" />
          <MovementForm accountId={accountId} type="withdrawal" />
        </div>
      </div>
      <div className="flex-1 overflow-y-auto px-6 py-4">
        <TransactionList accountId={accountId} />
      </div>
    </div>
  )
}
