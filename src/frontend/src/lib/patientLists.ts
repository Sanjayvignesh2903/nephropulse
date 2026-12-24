import { useCallback, useEffect, useState } from 'react'
import { FLAGSHIP_PATIENT_ID } from '../constants'

const PINNED_KEY = 'nephropulse_pinned_patients'
const RECENT_KEY = 'nephropulse_recent_patients'
const SYNC_EVENT = 'nephropulse:patient-lists-changed'

function readIds(key: string, fallback: string[]): string[] {
  try {
    const raw = window.localStorage.getItem(key)
    if (!raw) return fallback
    const parsed: unknown = JSON.parse(raw)
    if (Array.isArray(parsed)) {
      return parsed.filter((x): x is string => typeof x === 'string' && x.length > 0)
    }
    return fallback
  } catch {
    return fallback
  }
}

function writeIds(key: string, ids: string[]) {
  try {
    window.localStorage.setItem(key, JSON.stringify(ids))
    window.dispatchEvent(new Event(SYNC_EVENT))
  } catch {
    // ignore storage errors
  }
}

export function recordRecentPatient(patientId: string) {
  if (!patientId) return
  const current = readIds(RECENT_KEY, [FLAGSHIP_PATIENT_ID])
  const next = [patientId, ...current.filter((id) => id !== patientId)].slice(0, 5)
  writeIds(RECENT_KEY, next)
}

export function usePatientLists() {
  const [pinned, setPinned] = useState<string[]>(() => readIds(PINNED_KEY, [FLAGSHIP_PATIENT_ID]))
  const [recent, setRecent] = useState<string[]>(() => readIds(RECENT_KEY, [FLAGSHIP_PATIENT_ID]))

  useEffect(() => {
    const sync = () => {
      setPinned(readIds(PINNED_KEY, [FLAGSHIP_PATIENT_ID]))
      setRecent(readIds(RECENT_KEY, [FLAGSHIP_PATIENT_ID]))
    }
    window.addEventListener(SYNC_EVENT, sync)
    return () => window.removeEventListener(SYNC_EVENT, sync)
  }, [])

  const togglePin = useCallback((patientId: string) => {
    const current = readIds(PINNED_KEY, [FLAGSHIP_PATIENT_ID])
    const exists = current.includes(patientId)
    const next = exists ? current.filter((id) => id !== patientId) : [patientId, ...current].slice(0, 8)
    writeIds(PINNED_KEY, next)
  }, [])

  return { pinned, recent, togglePin }
}
