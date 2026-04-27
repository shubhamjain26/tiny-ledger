import { useMutation, useQueryClient } from '@tanstack/react-query'
import { postWithdrawal, type MovementRequest } from '../api/transactions'

export interface WithdrawalVars { body: MovementRequest; idempotencyKey?: string }

export function useWithdrawal(accountId: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ body, idempotencyKey }: WithdrawalVars) => postWithdrawal(accountId, body, idempotencyKey),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['account', accountId] })
      qc.invalidateQueries({ queryKey: ['accounts'] })
      qc.invalidateQueries({ queryKey: ['transactions', accountId] })
    },
  })
}
