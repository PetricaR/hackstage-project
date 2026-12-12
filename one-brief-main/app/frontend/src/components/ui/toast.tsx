import { Check } from 'lucide-react'
import { useCallback, useRef, useState, type ReactNode } from 'react'
import { ToastContext, type ToastTone } from '@/lib/toast'
import { cn } from '@/lib/utils'

type Toast = { id: number; tone: ToastTone; message: string }

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([])
  const seq = useRef(0)

  const push = useCallback((tone: ToastTone, message: string) => {
    const id = ++seq.current
    setToasts((current) => [...current, { id, tone, message }])
    window.setTimeout(() => setToasts((current) => current.filter((t) => t.id !== id)), 4500)
  }, [])

  return (
    <ToastContext.Provider value={push}>
      {children}
      <div className="pointer-events-none fixed inset-x-0 bottom-6 z-60 flex flex-col items-center gap-2 px-4">
        {toasts.map((toast) => (
          <div
            key={toast.id}
            className={cn(
              'pointer-events-auto flex max-w-md items-start gap-2.5 rounded-xl border px-4 py-3 text-sm shadow-pop animate-rise',
              toast.tone === 'success'
                ? 'border-ok-line bg-ok-tint text-ok'
                : toast.tone === 'danger'
                  ? 'border-bad-line bg-bad-tint text-bad'
                  : 'border-line bg-surface text-fg',
            )}
          >
            {toast.tone === 'success' && <Check className="mt-0.5 size-4 shrink-0" aria-hidden />}
            <span className="leading-relaxed">{toast.message}</span>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  )
}
