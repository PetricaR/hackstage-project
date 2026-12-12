import { useEffect, useRef } from 'react'

/**
 * Poll `fetcher` while `active` is true, stopping when `done` returns true.
 *
 * Stages 4, 5, 7 and 8 run as FastAPI BackgroundTasks, so the UI polls for their result
 * rather than holding a request open.
 */
export function usePolling<T>({
  active,
  fetcher,
  onData,
  done,
  intervalMs = 1200,
}: {
  active: boolean
  fetcher: () => Promise<T>
  onData: (data: T) => void
  done: (data: T) => boolean
  intervalMs?: number
}) {
  // Held in refs so changing callback identities don't restart the interval.
  const onDataRef = useRef(onData)
  const doneRef = useRef(done)
  const fetcherRef = useRef(fetcher)
  onDataRef.current = onData
  doneRef.current = done
  fetcherRef.current = fetcher

  useEffect(() => {
    if (!active) return

    let cancelled = false
    let timer: number | undefined

    const tick = async () => {
      try {
        const data = await fetcherRef.current()
        if (cancelled) return
        onDataRef.current(data)
        if (doneRef.current(data)) return
      } catch {
        // Transient failure (task still starting up) — keep polling; the stage's own
        // error field is what surfaces a real failure to the user.
      }
      if (!cancelled) timer = window.setTimeout(tick, intervalMs)
    }

    void tick()

    return () => {
      cancelled = true
      if (timer) window.clearTimeout(timer)
    }
  }, [active, intervalMs])
}
