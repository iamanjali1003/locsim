// Interactive map (Leaflet + OpenStreetMap). Click or drag the pin to choose a point; the pulsing dot
// shows the location currently being simulated.

import { useEffect, useRef } from "react"
import L from "leaflet"
import "leaflet/dist/leaflet.css"
import { LocateFixed, MousePointerClick, Minus, Plus } from "lucide-react"

import { Button } from "@/components/ui/button"
import { wrapLng } from "@/lib/coords"
import type { ActiveLocation, LatLng } from "@/lib/types"

export interface Focus {
  point: LatLng
  key: number // a new key moves the map to `point`, even if it's the same point again
  animate: boolean // fly there (user picked a point) or jump (page just opened)
}

interface MapViewProps {
  target: LatLng | null
  focus: Focus | null
  active: ActiveLocation | null
  onPick: (point: LatLng) => void
}

const pinIcon = L.divIcon({
  className: "",
  html: '<div class="locsim-pin"></div>',
  iconSize: [28, 28],
  iconAnchor: [14, 28],
})
const liveIcon = L.divIcon({
  className: "",
  html: '<div class="locsim-live"></div>',
  iconSize: [18, 18],
  iconAnchor: [9, 9],
})
const CLOSE_ZOOM = 15
// Solid background so the buttons stay readable on top of the map, in both themes.
const MAP_BUTTON =
  "bg-background shadow-sm hover:bg-muted dark:bg-background dark:hover:bg-muted"

export function MapView({ target, focus, active, onPick }: MapViewProps) {
  const container = useRef<HTMLDivElement>(null)
  const map = useRef<L.Map | null>(null)
  const pin = useRef<L.Marker | null>(null)
  const live = useRef<L.Marker | null>(null)
  const onPickRef = useRef(onPick)

  useEffect(() => {
    onPickRef.current = onPick
  }, [onPick])

  // Create the map once, and keep it sized to its container.
  useEffect(() => {
    if (!container.current) return
    const instance = L.map(container.current, {
      zoomControl: false, // replaced by the shadcn buttons below
      worldCopyJump: true,
      minZoom: 2,
      maxBounds: [
        [-85, -540],
        [85, 540],
      ], // no empty band above/below the world
      maxBoundsViscosity: 1,
    }).setView([25, 0], 2)
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution:
        '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    }).addTo(instance)
    instance.on("click", (e) =>
      onPickRef.current({ lat: e.latlng.lat, lng: wrapLng(e.latlng.lng) })
    )
    const resize = new ResizeObserver(() => instance.invalidateSize())
    resize.observe(container.current)
    map.current = instance
    return () => {
      resize.disconnect()
      instance.remove()
      map.current = pin.current = live.current = null
    }
  }, [])

  // Draggable pin for the chosen point.
  useEffect(() => {
    const instance = map.current
    if (!instance) return
    if (!target) {
      pin.current?.remove()
      pin.current = null
    } else if (pin.current) {
      pin.current.setLatLng([target.lat, target.lng])
    } else {
      const marker = L.marker([target.lat, target.lng], {
        icon: pinIcon,
        draggable: true,
        keyboard: false,
      })
      marker.on("dragend", () => {
        const p = marker.getLatLng()
        onPickRef.current({ lat: p.lat, lng: wrapLng(p.lng) })
      })
      pin.current = marker.addTo(instance)
    }
  }, [target])

  // Pulsing dot for the simulated location.
  useEffect(() => {
    const instance = map.current
    if (!instance) return
    if (!active) {
      live.current?.remove()
      live.current = null
      return
    }
    const position: L.LatLngTuple = [active.latitude, active.longitude]
    if (live.current) live.current.setLatLng(position)
    else
      live.current = L.marker(position, {
        icon: liveIcon,
        interactive: false,
        zIndexOffset: -100,
      }).addTo(instance)
  }, [active])

  // Move to a point chosen outside the map (search, quick pick, typed coordinates, page load).
  useEffect(() => {
    const instance = map.current
    if (!instance || !focus) return
    const center: L.LatLngTuple = [focus.point.lat, focus.point.lng]
    const zoom = Math.max(instance.getZoom(), CLOSE_ZOOM)
    if (focus.animate) instance.flyTo(center, zoom, { duration: 0.8 })
    else instance.setView(center, zoom)
  }, [focus])

  const showActive = () => {
    if (active && map.current)
      map.current.flyTo(
        [active.latitude, active.longitude],
        Math.max(map.current.getZoom(), CLOSE_ZOOM)
      )
  }

  return (
    <div className="locsim-map relative size-full">
      <div ref={container} className="absolute inset-0 z-0" />

      {!target && (
        <div className="pointer-events-none absolute top-3 left-1/2 z-[1000] -translate-x-1/2">
          <div className="flex items-center gap-2 rounded-full border bg-background/90 px-3 py-1.5 text-xs shadow-sm backdrop-blur">
            <MousePointerClick className="size-3.5 text-muted-foreground" />{" "}
            Click the map to choose a point
          </div>
        </div>
      )}

      <div className="absolute top-3 right-3 z-[1000] flex flex-col gap-1.5">
        <Button
          variant="outline"
          size="icon"
          className={MAP_BUTTON}
          onClick={() => map.current?.zoomIn()}
          aria-label="Zoom in"
        >
          <Plus />
        </Button>
        <Button
          variant="outline"
          size="icon"
          className={MAP_BUTTON}
          onClick={() => map.current?.zoomOut()}
          aria-label="Zoom out"
        >
          <Minus />
        </Button>
        {active && (
          <Button
            variant="outline"
            size="icon"
            className={MAP_BUTTON}
            onClick={showActive}
            aria-label="Show the simulated location"
          >
            <LocateFixed />
          </Button>
        )}
      </div>
    </div>
  )
}
