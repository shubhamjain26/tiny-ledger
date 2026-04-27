import type { Transaction } from '../api/transactions'

interface Props {
  transaction: Transaction
}

export function TransactionRow({ transaction }: Props) {
  const isCredit = transaction.type === 'deposit'
  const amount = transaction.amount
  const date = new Date(transaction.created_at).toLocaleString(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })

  return (
    <div className="flex items-center justify-between py-3 border-b border-slate-800 last:border-0">
      <div>
        <p className="text-sm font-medium text-white">
          {transaction.description || '(no description)'}
        </p>
        <p className="text-xs text-slate-500 mt-0.5">{date}</p>
      </div>
      <span className={`text-sm font-semibold ${isCredit ? 'text-emerald-400' : 'text-red-400'}`}>
        {isCredit ? '+' : '−'}${amount}
      </span>
    </div>
  )
}
