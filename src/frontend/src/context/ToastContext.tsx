import { CheckCircle2, Info, ShieldAlert, X } from 'lucide-react'
import { createContext, useCallback, useContext, useState, type ReactNode } from 'react'

type ToastTone = 'success' | 'error' | 'info'

interface ToastItem {
  id: number
  message: string
  tone: ToastTone
}

interface ToastApi {
  push: (message: string, tone?: ToastTone) => void
}

const ToastContext = createContext<ToastApi | null>(null)

let toastSeq = 1

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<ToastItem[]>([])

  const dismiss = useCallback((id: number) => {
    setToasts((current) => current.filter((item) => item.id !== id))
  }, [])

  const push = useCallback((message: string, tone: ToastTone = 'info') => {
    const id = toastSeq++
    setToasts((current) => [...current, { id, message, tone }])
    window.setTimeout(() => {
      setToasts((current) => current.filter((item) => item.id !== id))
    }, 4500)
  }, [])

  return (
    <ToastContext.Provider value={{ push }}>
      {children}
      <div
        aria-live="polite"
        className="pointer-events-none fixed bottom-4 right-4 z-[60] flex w-[min(100%-32px,400px)] flex-col gap-2.5"
      >
        {toasts.map((toast) => (
          <div
            key={toast.id}
            role={toast.tone === 'error' ? 'alert' : 'status'}
            className="np-toast-enter pointer-events-auto relative overflow-hidden rounded-card border border-line bg-card/95 px-4 py-3 text-sm text-navy-ink shadow-card-hover backdrop-blur-md"
          >
            <div className="flex items-start gap-2.5">
              {toast.tone === 'success' ? (
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald" aria-hidden />
              ) : toast.tone === 'error' ? (
                <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-crimson" aria-hidden />
              ) : (
                <Info className="mt-0.5 h-4 w-4 shrink-0 text-navy-brand" aria-hidden />
              )}
              <p className="min-w-0 flex-1 text-xs font-medium leading-relaxed text-navy-ink">{toast.message}</p>
              <button
                type="button"
                onClick={() => dismiss(toast.id)}
                aria-label="Dismiss notification"
                className="shrink-0 rounded p-0.5 text-slate transition-colors hover:bg-chip-bg hover:text-navy-ink"
              >
                <X className="h-3.5 w-3.5" aria-hidden />
              </button>
            </div>
            <div
              className={`np-toast-progress absolute bottom-0 left-0 right-0 h-[3px] ${
                toast.tone === 'success'
                  ? 'bg-emerald'
                  : toast.tone === 'error'
                    ? 'bg-crimson'
                    : 'bg-navy-brand'
              }`}
            />
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  )
}

export function useToast(): ToastApi {
  const ctx = useContext(ToastContext)
  if (!ctx) throw new Error('useToast must be used inside ToastProvider')
  return ctx
}
