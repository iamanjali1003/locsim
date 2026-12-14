// Keeps the UI in sync with the server: polls /api/status and wraps actions with a pending flag + toasts.

import { useCallback, useEffect, useRef, useState } from "react"
import { toast } from "sonner"

import { api } from "@/lib/api"
import type { Status } from "@/lib/types"

const POLL_INTERVAL_MS = 1500

export function useLocSim() {
  const [status, setStatus] = useState<Status | null>(null)
  const [offline, setOffline] = useState(false)
  const [pending, setPending] = useState(0) // number of actions in flight

  // Every request gets a number, and only responses newer than the last applied one are used, so
  // a slow poll that started before an action can't overwrite the action's fresher result.
  const nextRequest = useRef(0)
  const applied = useRef(0)
  const request = useCallback(async (call: () => Promise<Status>) => {
    const id = ++nextRequest.current
    const next = await call()
    if (id > applied.current) {
      applied.current = id
      setStatus(next)
    }
  }, [])

  useEffect(() => {
    let stopped = false
    let timer: number | undefined
    const poll = async () => {
      try {
        await request(api.status)
        if (!stopped) setOffline(false)
      } catch {
        if (!stopped) setOffline(true)
      }
      if (!stopped) timer = window.setTimeout(poll, POLL_INTERVAL_MS)
    }
    poll()
    return () => {
      stopped = true
      window.clearTimeout(timer)
    }
  }, [request])

  /** Runs an API call; shows `success` as a toast, or the server's error message. Resolves to true on success. */
  const run = useCallback(
    async (call: () => Promise<Status>, success?: string): Promise<boolean> => {
      setPending((n) => n + 1)
      try {
        await request(call)
        if (success) toast.success(success)
        return true
      } catch (error) {
        toast.error(error instanceof Error ? error.message : String(error))
        return false
      } finally {
        setPending((n) => n - 1)
      }
    },
    [request]
  )

  const device = status?.devices.find((d) => d.id === status.selected) ?? null
  const busy = pending > 0 || Boolean(status?.busy)

  return { status, offline, busy, device, run }
}
