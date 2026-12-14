// "Location" card: choose a point (search, coordinates, quick picks, recents), then simulate or restore.

import { useState, type ClipboardEvent } from "react"
import {
  ChevronDown,
  History,
  MapPin,
  Navigation,
  RotateCcw,
  Satellite,
  Star,
} from "lucide-react"

import { PlaceSearch } from "@/components/place-search"
import { Button } from "@/components/ui/button"
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Separator } from "@/components/ui/separator"
import { format, formatLatLng, isValid, parseLatLng } from "@/lib/coords"
import { QUICK_PICKS, loadRecent, rememberRecent } from "@/lib/places"
import type { ActiveLocation, Device, LatLng } from "@/lib/types"

interface LocationCardProps {
  device: Device | null
  active: ActiveLocation | null
  target: LatLng | null
  busy: boolean
  /** `pan` moves the map to the point (not wanted when the point came from a map click). */
  onTarget: (point: LatLng, pan: boolean) => void
  onSimulate: (point: LatLng) => Promise<boolean>
  onRestore: () => void
}

type Draft = { lat: string; lng: string }

export function LocationCard({
  device,
  active,
  target,
  busy,
  onTarget,
  onSimulate,
  onRestore,
}: LocationCardProps) {
  // While typing, inputs show the raw text (draft); otherwise they show the chosen point.
  const [draft, setDraft] = useState<Draft | null>(null)
  const [recent, setRecent] = useState<LatLng[]>(loadRecent)
  const shown: Draft = draft ?? {
    lat: target ? format(target.lat) : "",
    lng: target ? format(target.lng) : "",
  }
  const complete = Boolean(draft && draft.lat.trim() && draft.lng.trim())
  const draftPoint = draft
    ? { lat: Number(draft.lat), lng: Number(draft.lng) }
    : null
  const draftInvalid = complete && !isValid(draftPoint!.lat, draftPoint!.lng)

  // A point chosen elsewhere (map click, search) replaces whatever is being typed. Adjusting state
  // during render is React's recommended alternative to an effect for this.
  const [previousTarget, setPreviousTarget] = useState(target)
  if (target !== previousTarget) {
    setPreviousTarget(target)
    const matchesDraft =
      draftPoint &&
      target &&
      draftPoint.lat === target.lat &&
      draftPoint.lng === target.lng
    if (!matchesDraft) setDraft(null)
  }

  const edit = (field: keyof Draft, value: string) => {
    const next = { ...shown, [field]: value }
    setDraft(next)
    const lat = Number(next.lat)
    const lng = Number(next.lng)
    if (next.lat.trim() && next.lng.trim() && isValid(lat, lng))
      onTarget({ lat, lng }, false)
  }

  // Leaving a field (or pressing Enter) with a complete, valid pair moves the map there.
  // Half-typed input is kept, so tabbing from latitude to longitude doesn't lose anything.
  const commit = () => {
    if (!complete || draftInvalid) return
    onTarget(draftPoint!, true)
    setDraft(null)
  }

  // Pasting "lat, lng" or a map link into either field fills both.
  const paste = (event: ClipboardEvent<HTMLInputElement>) => {
    const point = parseLatLng(event.clipboardData.getData("text"))
    if (!point) return
    event.preventDefault()
    setDraft(null)
    onTarget(point, true)
  }

  const simulate = async () => {
    if (target && (await onSimulate(target))) setRecent(rememberRecent(target))
  }

  const canSimulate = Boolean(target && device?.ready && !busy && !draftInvalid)

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <MapPin className="size-4 text-muted-foreground" /> Location
        </CardTitle>
        <CardDescription>
          Click the map, search, or enter coordinates.
        </CardDescription>
      </CardHeader>

      <CardContent className="flex flex-col gap-4">
        <PlaceSearch onSelect={(point) => onTarget(point, true)} />

        <div className="grid grid-cols-2 gap-3">
          {(["lat", "lng"] as const).map((field) => (
            <div key={field} className="flex flex-col gap-1.5">
              <Label
                htmlFor={`coord-${field}`}
                className="text-xs text-muted-foreground"
              >
                {field === "lat" ? "Latitude" : "Longitude"}
              </Label>
              <Input
                id={`coord-${field}`}
                inputMode="decimal"
                autoComplete="off"
                placeholder={field === "lat" ? "-90 … 90" : "-180 … 180"}
                value={shown[field]}
                onChange={(e) => edit(field, e.target.value)}
                onBlur={commit}
                onKeyDown={(e) => e.key === "Enter" && commit()}
                onPaste={paste}
                aria-invalid={draftInvalid || undefined}
                className="font-mono tabular-nums"
              />
            </div>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="outline" size="sm">
                <Star /> Quick picks <ChevronDown />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="start" className="w-60">
              {QUICK_PICKS.map((place) => (
                <DropdownMenuItem
                  key={place.name}
                  onSelect={() => onTarget(place, true)}
                >
                  <MapPin />
                  <span className="flex flex-col">
                    <span>{place.name}</span>
                    <span className="text-xs text-muted-foreground">
                      {place.detail}
                    </span>
                  </span>
                </DropdownMenuItem>
              ))}
            </DropdownMenuContent>
          </DropdownMenu>
          {recent.slice(0, 3).map((point) => (
            <Button
              key={`${point.lat},${point.lng}`}
              variant="secondary"
              size="sm"
              className="font-mono text-xs"
              onClick={() => onTarget(point, true)}
              title="Recently simulated"
            >
              <History /> {formatLatLng(point, 3)}
            </Button>
          ))}
        </div>

        <Separator />

        <ActiveState device={device} active={active} />

        <div className="grid grid-cols-2 gap-2">
          <Button size="lg" onClick={simulate} disabled={!canSimulate}>
            <Navigation /> Simulate
          </Button>
          {/* Stays enabled while simulating even if the device vanished, so the simulation can be ended. */}
          <Button
            size="lg"
            variant="outline"
            onClick={onRestore}
            disabled={busy || (!device && !active)}
          >
            <RotateCcw /> Restore real GPS
          </Button>
        </div>
        <p className="text-xs text-muted-foreground">
          Keep LocSim running while you test. Quitting it (Ctrl+C) restores the
          real location.
        </p>
      </CardContent>
    </Card>
  )
}

function ActiveState({
  device,
  active,
}: {
  device: Device | null
  active: ActiveLocation | null
}) {
  if (active) {
    const since = new Date(active.since * 1000).toLocaleTimeString([], {
      hour: "2-digit",
      minute: "2-digit",
    })
    return (
      <div className="flex items-center gap-3 rounded-lg border border-primary/30 bg-primary/5 p-3">
        <div className="flex size-8 shrink-0 items-center justify-center rounded-full bg-primary text-primary-foreground">
          <Navigation className="size-4" />
        </div>
        <div className="min-w-0">
          <p className="font-medium">
            Simulating{device ? ` on ${device.name}` : ""}
          </p>
          <p className="truncate font-mono text-xs text-muted-foreground tabular-nums">
            {formatLatLng({ lat: active.latitude, lng: active.longitude })} ·
            since {since}
          </p>
        </div>
      </div>
    )
  }
  return (
    <div className="flex items-center gap-3 rounded-lg bg-muted/60 p-3">
      <div className="flex size-8 shrink-0 items-center justify-center rounded-full bg-background">
        <Satellite className="size-4 text-muted-foreground" />
      </div>
      <p className="text-muted-foreground">
        {device?.ready
          ? "The device is using its real GPS."
          : "Select a ready device to simulate a location."}
      </p>
    </div>
  )
}
