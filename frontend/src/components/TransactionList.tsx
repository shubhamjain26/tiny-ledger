import { useTransactions } from '../hooks/useTransactions'
import { TransactionRow } from './TransactionRow'

interface Props {
  accountId: string
}

export function TransactionList({ accountId }: Props) {
  const { data, isLoading, isError, isFetchingNextPage, hasNextPage, fetchNextPage } =
    useTransactions(accountId)

  const allTxs = data?.pages.flatMap((p) => p.items) ?? []

  if (isError) {
    return <p className="text-red-400 p-4 text-sm">Failed to load transactions.</p>
  }

  return (
    <div>
      <p className="text-xs text-slate-500 uppercase tracking-wider mb-3">Transaction History</p>
      {isLoading && <p className="text-xs text-slate-500">Loading…</p>}
      {!isLoading && allTxs.length === 0 && (
        <p className="text-xs text-slate-500">No transactions yet.</p>
      )}
      {allTxs.map((tx) => (
        <TransactionRow key={tx.id} transaction={tx} />
      ))}
      {hasNextPage && (
        <button
          onClick={() => fetchNextPage()}
          disabled={isFetchingNextPage}
          className="mt-3 w-full text-center text-xs text-purple-400 border border-purple-800 rounded py-1.5 hover:bg-purple-900/30 disabled:opacity-50"
        >
          {isFetchingNextPage ? 'Loading…' : 'Load more'}
        </button>
      )}
    </div>
  )
}
