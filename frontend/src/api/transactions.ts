import { request } from './client'

export interface Transaction {
  id: string
  type: 'deposit' | 'withdrawal'
  amount: string
  description: string
  created_at: string
}

export interface TransactionsPage {
  items: Transaction[]
  next_cursor: string | null
}

export interface MovementRequest {
  amount: string
  description?: string
}

export function listTransactions(
  accountId: string,
  limit = 20,
  cursor?: string,
): Promise<TransactionsPage> {
  const params = new URLSearchParams({ limit: String(limit) })
  if (cursor) params.set('cursor', cursor)
  return request('GET', `/api/v1/accounts/${accountId}/transactions?${params}`)
}

export function postDeposit(accountId: string, body: MovementRequest, idempotencyKey?: string): Promise<Transaction> {
  return request('POST', `/api/v1/accounts/${accountId}/deposits`, body, {
    'Idempotency-Key': idempotencyKey ?? crypto.randomUUID(),
  })
}

export function postWithdrawal(accountId: string, body: MovementRequest, idempotencyKey?: string): Promise<Transaction> {
  return request('POST', `/api/v1/accounts/${accountId}/withdrawals`, body, {
    'Idempotency-Key': idempotencyKey ?? crypto.randomUUID(),
  })
}
