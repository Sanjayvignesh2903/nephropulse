import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import { DEFAULT_NURSE_ID, NURSE_STORAGE_KEY } from '../constants'

interface NurseState {
  nurseId: string
  setNurseId: (value: string) => boolean
}

const NurseContext = createContext<NurseState | null>(null)

export function NurseProvider({ children }: { children: ReactNode }) {
  const [nurseId, setNurseIdState] = useState(DEFAULT_NURSE_ID)

  useEffect(() => {
    try {
      const saved = localStorage.getItem(NURSE_STORAGE_KEY)
      if (saved && saved.trim().length >= 2) setNurseIdState(saved.trim().slice(0, 64))
    } catch {
      /* private mode */
    }
  }, [])

  const value = useMemo<NurseState>(
    () => ({
      nurseId,
      setNurseId: (next: string) => {
        const trimmed = next.trim().slice(0, 64)
        if (trimmed.length < 2) return false
        setNurseIdState(trimmed)
        try {
          localStorage.setItem(NURSE_STORAGE_KEY, trimmed)
        } catch {
          /* ignore quota / private mode */
        }
        return true
      },
    }),
    [nurseId],
  )

  return <NurseContext.Provider value={value}>{children}</NurseContext.Provider>
}

export function useNurse(): NurseState {
  const ctx = useContext(NurseContext)
  if (!ctx) throw new Error('useNurse must be used inside NurseProvider')
  return ctx
}
