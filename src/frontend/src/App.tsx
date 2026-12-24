import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { HashRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AppShell } from './components/layout/AppShell'
import { PageErrorBoundary } from './components/ui/PageErrorBoundary'
import { AuthProvider, useAuth } from './context/AuthContext'
import { ConnectivityProvider } from './context/ConnectivityContext'
import { NurseProvider } from './context/NurseContext'
import { ToastProvider } from './context/ToastContext'
import { Approvals } from './pages/Approvals'
import { AuthPortal } from './pages/AuthPortal'
import { Benchmark } from './pages/Benchmark'
import { Guide } from './pages/Guide'
import { Overview } from './pages/Overview'
import { PatientRecordPage } from './pages/PatientRecordPage'
import { Workbench } from './pages/Workbench'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
})

function ProtectedShell({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth()
  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center text-sm font-medium text-navy-brand">
        Loading clinical session…
      </div>
    )
  }
  if (!user) {
    return <Navigate to="/login" replace />
  }
  return (
    <AppShell>
      <PageErrorBoundary>{children}</PageErrorBoundary>
    </AppShell>
  )
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ConnectivityProvider>
        <AuthProvider>
          <NurseProvider>
            <ToastProvider>
              <HashRouter>
                <Routes>
                  <Route path="/login" element={<AuthPortal />} />
                  <Route
                    path="/"
                    element={
                      <ProtectedShell>
                        <Overview />
                      </ProtectedShell>
                    }
                  />
                  <Route
                    path="/overview"
                    element={
                      <ProtectedShell>
                        <Overview />
                      </ProtectedShell>
                    }
                  />
                  <Route
                    path="/workbench"
                    element={
                      <ProtectedShell>
                        <Workbench />
                      </ProtectedShell>
                    }
                  />
                  <Route
                    path="/workbench/:patientId"
                    element={
                      <ProtectedShell>
                        <Workbench />
                      </ProtectedShell>
                    }
                  />
                  <Route
                    path="/approvals"
                    element={
                      <ProtectedShell>
                        <Approvals />
                      </ProtectedShell>
                    }
                  />
                  <Route
                    path="/care-review"
                    element={
                      <ProtectedShell>
                        <Approvals />
                      </ProtectedShell>
                    }
                  />
                  <Route
                    path="/patient/:patientId"
                    element={
                      <ProtectedShell>
                        <PatientRecordPage />
                      </ProtectedShell>
                    }
                  />
                  <Route
                    path="/benchmark"
                    element={
                      <ProtectedShell>
                        <Benchmark />
                      </ProtectedShell>
                    }
                  />
                  <Route
                    path="/guide"
                    element={
                      <ProtectedShell>
                        <Guide />
                      </ProtectedShell>
                    }
                  />
                  <Route path="*" element={<Navigate to="/" replace />} />
                </Routes>
              </HashRouter>
            </ToastProvider>
          </NurseProvider>
        </AuthProvider>
      </ConnectivityProvider>
    </QueryClientProvider>
  )
}
