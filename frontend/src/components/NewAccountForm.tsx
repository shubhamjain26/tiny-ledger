import { useState } from 'react'
import { useCreateAccount } from '../hooks/useCreateAccount'
import { ApiError } from '../api/client'

interface Props {
  onDone: () => void
}

export function NewAccountForm({ onDone }: Props) {
  const [name, setName] = useState('')
  const [error, setError] = useState<string | null>(null)
  const mutation = useCreateAccount()

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    try {
      await mutation.mutateAsync(name.trim())
      setName('')
      onDone()
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : 'Failed to create account')
    }
  }

  return (
    <form onSubmit={submit} className="px-3 py-2 border-t border-slate-700">
      <input
        value={name}
        onChange={(e) => setName(e.target.value)}
        placeholder="Account name"
        className="w-full bg-slate-800 border border-slate-600 rounded px-2 py-1.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-purple-500"
      />
      {error && <p className="text-red-400 text-xs mt-1">{error}</p>}
      <div className="flex gap-2 mt-2">
        <button
          type="submit"
          disabled={mutation.isPending || !name.trim()}
          className="flex-1 bg-purple-700 hover:bg-purple-600 disabled:opacity-50 text-white text-xs py-1.5 rounded"
        >
          {mutation.isPending ? 'Creating…' : 'Create'}
        </button>
        <button
          type="button"
          onClick={onDone}
          className="flex-1 bg-slate-700 hover:bg-slate-600 text-slate-300 text-xs py-1.5 rounded"
        >
          Cancel
        </button>
      </div>
    </form>
  )
}
