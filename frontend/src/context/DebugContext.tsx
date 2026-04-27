import React, { createContext, useContext, useEffect, useState } from 'react'
import { type ApiLogEntry, MAX_ENTRIES, setDispatch } from './debugBus'

export type { ApiLogEntry }

interface DebugContextValue {
  entries: ApiLogEntry[]
  clear: () => void
  enabled: boolean
  setEnabled: (v: boolean) => void
}

const DebugContext = createContext<DebugContextValue>({
  entries: [],
  clear: () => {},
  enabled: false,
  setEnabled: () => {},
})

export function DebugProvider({ children }: { children: React.ReactNode }) {
  const [entries, setEntries] = useState<ApiLogEntry[]>([])
  const [enabled, setEnabled] = useState(
    () => new URLSearchParams(window.location.search).get('debug') === 'true'
  )

  useEffect(() => {
    setDispatch((entry) =>
      setEntries((prev) => [entry, ...prev].slice(0, MAX_ENTRIES))
    )
    return () => setDispatch(null)
  }, [])

  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if (e.ctrlKey && e.shiftKey && e.key === 'D') setEnabled((v) => !v)
    }
    window.addEventListener('keydown', handler)
    return () => window.removeEventListener('keydown', handler)
  }, [])

  const clear = () => setEntries([])

  return (
    <DebugContext.Provider value={{ entries, clear, enabled, setEnabled }}>
      {children}
    </DebugContext.Provider>
  )
}

export function useDebugLog() {
  return useContext(DebugContext)
}
