/**
 * Toast plumbing, kept out of the component files so fast refresh stays happy.
 *
 * Confirmation for actions whose result is off-screen — an upload queued for analysis, a
 * Brand DNA locked, a packshot found in the promotions feed.
 */

import { createContext, useContext } from 'react'

export type ToastTone = 'info' | 'success' | 'danger'

export type PushToast = (tone: ToastTone, message: string) => void

export const ToastContext = createContext<PushToast>(() => {})

export function useToast(): PushToast {
  return useContext(ToastContext)
}
