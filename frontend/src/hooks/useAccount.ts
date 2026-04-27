import { useQuery } from '@tanstack/react-query'
import { getAccount } from '../api/accounts'

export function useAccount(id: string | null) {
  return useQuery({
    queryKey: ['account', id],
    queryFn: () => getAccount(id!),
    enabled: id !== null,
  })
}
