// Page layout. Desktop: cards on the left, map on the right. Phones/tablets: map on top, cards below.

import { useCallback, useState } from "react"

import { ActivityCard } from "@/components/activity-card"
import { AppHeader } from "@/components/app-header"
import { DeviceCard } from "@/components/device-card"
import { LocationCard } from "@/components/location-card"
import { MapView, type Focus } from "@/components/map-view"
import { SetupCard } from "@/components/setup-card"
import { Toaster } from "@/components/ui/sonner"
import { TooltipProvider } from "@/components/ui/tooltip"
import { useLocSim } from "@/hooks/use-locsim"
import { api } from "@/lib/api"
import { formatLatLng } from "@/lib/coords"
import type { LatLng } from "@/lib/types"

export function App() {
  const { status, offline, busy, device, run } = useLocSim()
  const [target, setTarget] = useState<LatLng | null>(null) // the point chosen in the UI
  const [focus, setFocus] = useState<Focus | null>(null) // where the map should fly to

  const choose = useCallback((point: LatLng, pan: boolean) => {
    setTarget(point)
    if (pan) setFocus({ point, key: Date.now(), animate: true })
  }, [])

  const active = status?.current ?? null
  // Opened mid-simulation? Start from the simulated point, and center the map on it once.
  const shownTarget =
    target ?? (active ? { lat: active.latitude, lng: active.longitude } : null)
  const [loaded, setLoaded] = useState(false)
  if (!loaded && status) {
    setLoaded(true)
    if (active)
      setFocus({
        point: { lat: active.latitude, lng: active.longitude },
        key: 0,
        animate: false,
      })
  }

  return (
    <TooltipProvider>
      <div className="flex h-svh flex-col">
        <AppHeader status={status} offline={offline} device={device} />

        <main className="flex min-h-0 flex-1 flex-col overflow-y-auto lg:grid lg:grid-cols-[420px_1fr] lg:overflow-hidden">
          <section
            className="h-[45svh] shrink-0 lg:order-2 lg:h-auto"
            aria-label="Map"
          >
            <MapView
              target={shownTarget}
              focus={focus}
              active={active}
              onPick={(point) => choose(point, false)}
            />
          </section>

          <aside className="flex flex-col gap-4 p-4 *:shrink-0 lg:order-1 lg:overflow-y-auto lg:border-r">
            <DeviceCard
              status={status}
              busy={busy}
              onRefresh={() => run(api.refresh)}
              onSelect={(id) => run(() => api.select(id))}
            />
            {device && (
              <SetupCard
                device={device}
                busy={busy}
                onAction={(action) => run(() => api.action(action))}
              />
            )}
            <LocationCard
              device={device}
              active={active}
              target={shownTarget}
              busy={busy}
              onTarget={choose}
              onSimulate={(point) =>
                run(
                  () => api.simulate(point.lat, point.lng),
                  `Simulating ${formatLatLng(point)}`
                )
              }
              onRestore={() => run(api.restore, "Real GPS location restored")}
            />
            <ActivityCard log={status?.log ?? []} />
            <footer className="px-1 pb-2 text-xs text-muted-foreground">
              LocSim {status?.app.version} · For development and testing on
              devices you own.
            </footer>
          </aside>
        </main>
      </div>
      <Toaster position="bottom-right" />
    </TooltipProvider>
  )
}

export default App
