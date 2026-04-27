import type { Account } from '../api/accounts'

interface Props {
  account: Account
  selected: boolean
  onClick: () => void
}

export function AccountItem({ account, selected, onClick }: Props) {
  return (
    <button
      onClick={onClick}
      className={`w-full text-left px-4 py-3 border-l-2 transition-colors ${
        selected
          ? 'border-purple-500 bg-purple-900/30 text-white'
          : 'border-transparent text-slate-400 hover:text-white hover:bg-slate-700/40'
      }`}
    >
      <div className="text-sm font-medium truncate">{account.name}</div>
      <div className="text-xs text-emerald-400 mt-0.5">${account.balance}</div>
    </button>
  )
}
