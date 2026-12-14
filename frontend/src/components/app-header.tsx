// Top bar: logo, name, live status and theme switcher.

import { LocateFixed } from "lucide-react"

import { StatusPill } from "@/components/status-pill"
import { ThemeToggle } from "@/components/theme-toggle"
import type { Device, Status } from "@/lib/types"

interface AppHeaderProps {
  status: Status | null
  offline: boolean
  device: Device | null
}

export function AppHeader({ status, offline, device }: AppHeaderProps) {
  return (
    <header className="flex h-14 shrink-0 items-center gap-3 border-b bg-background/80 px-4 backdrop-blur">
      <div className="flex size-8 items-center justify-center rounded-lg bg-primary text-primary-foreground">
        <LocateFixed className="size-4.5" />
      </div>
      <div className="flex min-w-0 items-baseline gap-2">
        <h1 className="text-base font-semibold tracking-tight">LocSim</h1>
        <p className="hidden truncate text-sm text-muted-foreground md:block">
          Location simulator for iPhone &amp; Android
        </p>
      </div>
      <div className="ml-auto flex items-center gap-2">
        <StatusPill status={status} offline={offline} device={device} />
        <ThemeToggle />
      </div>
    </header>
  )
}
