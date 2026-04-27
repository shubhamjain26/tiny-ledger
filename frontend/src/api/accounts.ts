import { request } from './client'

export interface Account {
  id: string
  name: string
  balance: string
  created_at: string
}

export interface AccountsPage {
  items: Account[]
  next_cursor: string | null
}

export function listAccounts(limit = 20, cursor?: string): Promise<AccountsPage> {
  const params = new URLSearchParams({ limit: String(limit) })
  if (cursor) params.set('cursor', cursor)
  return request('GET', `/api/v1/accounts?${params}`)
}

export function getAccount(id: string): Promise<Account> {
  return request('GET', `/api/v1/accounts/${id}`)
}

export function createAccount(name: string): Promise<Account> {
  return request('POST', '/api/v1/accounts', { name })
}
