// The header badge: what the app is doing right now, at a glance.

import { Loader2, Unplug } from "lucide-react"

import { Badge } from "@/components/ui/badge"
import type { Device, Status } from "@/lib/types"

interface StatusPillProps {
  status: Status | null
  offline: boolean
  device: Device | null
}

export function StatusPill({ status, offline, device }: StatusPillProps) {
  if (offline) {
    return (
      <Badge variant="destructive">
        <Unplug /> Server stopped
      </Badge>
    )
  }
  if (!status || status.busy) {
    return (
      <Badge variant="secondary" className="max-w-56 sm:max-w-80">
        <Loader2 className="animate-spin" />
        <span className="truncate">{status?.busy ?? "Starting…"}</span>
      </Badge>
    )
  }
  if (status.current) {
    return (
      <Badge className="bg-live text-live-foreground">
        <span className="relative flex size-2">
          <span className="absolute inline-flex size-full animate-ping rounded-full bg-current opacity-75" />
          <span className="relative inline-flex size-2 rounded-full bg-current" />
        </span>
        Simulating
      </Badge>
    )
  }
  return (
    <Badge variant="outline">
      <span
        className={
          device
            ? "size-2 rounded-full bg-emerald-500"
            : "size-2 rounded-full bg-muted-foreground/50"
        }
      />
      {device ? "Real GPS" : "No device"}
    </Badge>
  )
}
