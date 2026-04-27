export interface ApiLogEntry {
  id: number
  method: string
  url: string
  status: number
  latencyMs: number
  requestHeaders?: Record<string, string>
  requestBody?: unknown
  responseBody?: unknown
  timestamp: number
}

export const MAX_ENTRIES = 50

export let _dispatch: ((entry: ApiLogEntry) => void) | null = null
export let _counter = 0

export function setDispatch(fn: ((entry: ApiLogEntry) => void) | null) {
  _dispatch = fn
}

export function emitDebugEvent(entry: Omit<ApiLogEntry, 'id' | 'timestamp'>) {
  if (_dispatch) {
    _dispatch({ ...entry, id: ++_counter, timestamp: Date.now() })
  }
}
