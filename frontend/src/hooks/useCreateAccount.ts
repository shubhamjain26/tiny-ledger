import { useMutation, useQueryClient } from '@tanstack/react-query'
import { createAccount } from '../api/accounts'

export function useCreateAccount() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (name: string) => createAccount(name),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['accounts'] })
    },
  })
}
