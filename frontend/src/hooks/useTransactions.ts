import { useInfiniteQuery } from '@tanstack/react-query'
import { listTransactions } from '../api/transactions'

export function useTransactions(accountId: string | null) {
  return useInfiniteQuery({
    queryKey: ['transactions', accountId],
    queryFn: ({ pageParam }) =>
      listTransactions(accountId!, 20, pageParam as string | undefined),
    initialPageParam: undefined as string | undefined,
    getNextPageParam: (lastPage) => lastPage.next_cursor ?? undefined,
    enabled: accountId !== null,
  })
}
