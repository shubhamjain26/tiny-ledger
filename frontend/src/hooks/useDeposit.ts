import { useMutation, useQueryClient } from '@tanstack/react-query'
import { postDeposit, type MovementRequest } from '../api/transactions'

export interface DepositVars { body: MovementRequest; idempotencyKey?: string }

export function useDeposit(accountId: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ body, idempotencyKey }: DepositVars) => postDeposit(accountId, body, idempotencyKey),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['account', accountId] })
      qc.invalidateQueries({ queryKey: ['accounts'] })
      qc.invalidateQueries({ queryKey: ['transactions', accountId] })
    },
  })
}
