import { createContext, useContext, type ReactNode } from 'react'
import { useHealthQuery } from '../api/queries'

interface ConnectivityState {
  online: boolean
}

const ConnectivityContext = createContext<ConnectivityState>({ online: true })

export function ConnectivityProvider({ children }: { children: ReactNode }) {
  const health = useHealthQuery()
  const online = !health.isError
  return <ConnectivityContext.Provider value={{ online }}>{children}</ConnectivityContext.Provider>
}

export function useOnline(): boolean {
  return useContext(ConnectivityContext).online
}
