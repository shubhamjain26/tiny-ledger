import { useInfiniteQuery, useQueryClient } from '@tanstack/react-query'
import { useCallback } from 'react'
import { listAccounts } from '../api/accounts'

export function useAccounts() {
  const queryClient = useQueryClient()

  const query = useInfiniteQuery({
    queryKey: ['accounts'],
    queryFn: ({ pageParam }) => listAccounts(20, pageParam as string | undefined),
    initialPageParam: undefined as string | undefined,
    getNextPageParam: (lastPage) => lastPage.next_cursor ?? undefined,
  })

  const accounts = query.data?.pages.flatMap((p) => p.items) ?? []

  const loadMore = useCallback(() => {
    if (query.hasNextPage && !query.isFetchingNextPage) {
      query.fetchNextPage()
    }
  }, [query])

  const invalidate = useCallback(() => {
    queryClient.invalidateQueries({ queryKey: ['accounts'] })
  }, [queryClient])

  return {
    accounts,
    isLoading: query.isLoading,
    error: query.error,
    hasMore: !!query.hasNextPage,
    loadMore,
    invalidate,
  }
}
