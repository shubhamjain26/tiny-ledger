import { useState } from 'react'
import { useDeposit } from '../hooks/useDeposit'
import { useWithdrawal } from '../hooks/useWithdrawal'
import { ApiError } from '../api/client'

interface Props {
  accountId: string
  type: 'deposit' | 'withdrawal'
}

function RefreshIcon() {
  return (
    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
      <path d="M21 2v6h-6" /><path d="M3 12a9 9 0 0 1 15-6.7L21 8" />
      <path d="M3 22v-6h6" /><path d="M21 12a9 9 0 0 1-15 6.7L3 16" />
    </svg>
  )
}

export function MovementForm({ accountId, type }: Props) {
  const [amount, setAmount] = useState('')
  const [description, setDescription] = useState('')
  const [idempotencyKey, setIdempotencyKey] = useState<string>(() => crypto.randomUUID())
  const [error, setError] = useState<string | null>(null)

  const deposit = useDeposit(accountId)
  const withdrawal = useWithdrawal(accountId)
  const mutation = type === 'deposit' ? deposit : withdrawal
  const isDeposit = type === 'deposit'

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    try {
      await mutation.mutateAsync({ body: { amount, description: description || undefined }, idempotencyKey })
      setAmount('')
      setDescription('')
      setIdempotencyKey(crypto.randomUUID())
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : 'Request failed')
    }
  }

  return (
    <form onSubmit={submit} className="bg-slate-900 border border-slate-700 rounded-lg p-3">
      <p className={`text-xs uppercase tracking-wider mb-2 ${isDeposit ? 'text-emerald-400' : 'text-red-400'}`}>
        {isDeposit ? 'Deposit' : 'Withdraw'}
      </p>
      <div className="flex gap-2">
        <input
          value={amount}
          onChange={(e) => setAmount(e.target.value)}
          placeholder="Amount"
          className="w-24 bg-slate-800 border border-slate-600 rounded px-2 py-1.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-purple-500"
        />
        <input
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          placeholder="Description (optional)"
          className="flex-1 bg-slate-800 border border-slate-600 rounded px-2 py-1.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-purple-500"
        />
        <button
          type="submit"
          disabled={mutation.isPending || !amount.trim()}
          className={`px-3 py-1.5 rounded text-sm font-medium disabled:opacity-50 ${
            isDeposit
              ? 'bg-emerald-800 hover:bg-emerald-700 text-emerald-300'
              : 'bg-red-900 hover:bg-red-800 text-red-300'
          }`}
        >
          {mutation.isPending ? '…' : isDeposit ? '+' : '−'}
        </button>
      </div>
      <div className="flex items-center gap-1.5 mt-2">
        <span className="text-xs text-slate-500 flex-shrink-0">Idempotency-Key</span>
        <input
          value={idempotencyKey}
          onChange={(e) => setIdempotencyKey(e.target.value)}
          className="flex-1 min-w-0 bg-slate-800 border border-slate-700 rounded px-2 py-0.5 text-xs font-mono text-slate-400 focus:outline-none focus:border-purple-500"
        />
        <button
          type="button"
          onClick={() => setIdempotencyKey(crypto.randomUUID())}
          title="Generate new key"
          className="text-slate-500 hover:text-slate-300 flex-shrink-0"
        >
          <RefreshIcon />
        </button>
      </div>
      {error && <p className="text-red-400 text-xs mt-1.5">{error}</p>}
    </form>
  )
}
