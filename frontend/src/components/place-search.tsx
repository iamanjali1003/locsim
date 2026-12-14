// Search box: finds places through OpenStreetMap Nominatim, or accepts pasted coordinates / map links.

import { useEffect, useRef, useState, type FormEvent } from "react"
import { Loader2, MapPin, Search, X } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { parseLatLng } from "@/lib/coords"
import { searchPlaces, type Place } from "@/lib/places"
import type { LatLng } from "@/lib/types"

export function PlaceSearch({
  onSelect,
}: {
  onSelect: (point: LatLng) => void
}) {
  const [query, setQuery] = useState("")
  const [results, setResults] = useState<Place[] | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const root = useRef<HTMLFormElement>(null)

  // Close the result list when clicking anywhere else.
  useEffect(() => {
    const close = (event: MouseEvent) => {
      if (!root.current?.contains(event.target as Node)) setResults(null)
    }
    document.addEventListener("mousedown", close)
    return () => document.removeEventListener("mousedown", close)
  }, [])

  const choose = (point: LatLng) => {
    onSelect(point)
    setResults(null)
  }

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    const text = query.trim()
    if (!text) return
    const coordinates = parseLatLng(text)
    if (coordinates) return choose(coordinates)

    setLoading(true)
    setError(null)
    try {
      setResults(await searchPlaces(text))
    } catch {
      setError(
        "Search is unavailable right now. Check your internet connection."
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <form ref={root} onSubmit={submit} className="relative" role="search">
      <Search className="pointer-events-none absolute top-1/2 left-2.5 size-4 -translate-y-1/2 text-muted-foreground" />
      <Input
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        onKeyDown={(e) => e.key === "Escape" && setResults(null)}
        placeholder="Search a place, or paste coordinates"
        aria-label="Search for a place"
        className="pr-9 pl-8"
      />
      <div className="absolute top-1/2 right-1.5 -translate-y-1/2">
        {loading ? (
          <Loader2 className="size-4 animate-spin text-muted-foreground" />
        ) : (
          query && (
            <Button
              type="button"
              variant="ghost"
              size="icon-xs"
              aria-label="Clear search"
              onClick={() => {
                setQuery("")
                setResults(null)
              }}
            >
              <X />
            </Button>
          )
        )}
      </div>

      {results && (
        <div className="absolute z-[1100] mt-1 w-full rounded-lg border bg-popover p-1 text-popover-foreground shadow-md">
          {results.length === 0 ? (
            <p className="p-2 text-muted-foreground">No places found.</p>
          ) : (
            results.map((place) => (
              <button
                key={`${place.lat},${place.lng}`}
                type="button"
                onClick={() => {
                  setQuery(place.name)
                  choose(place)
                }}
                className="flex w-full items-start gap-2 rounded-md p-2 text-left hover:bg-muted focus-visible:bg-muted focus-visible:outline-none"
              >
                <MapPin className="mt-0.5 size-4 shrink-0 text-muted-foreground" />
                <span className="min-w-0">
                  <span className="block truncate font-medium">
                    {place.name}
                  </span>
                  {place.detail && (
                    <span className="block truncate text-xs text-muted-foreground">
                      {place.detail}
                    </span>
                  )}
                </span>
              </button>
            ))
          )}
        </div>
      )}
      {error && <p className="mt-1.5 text-xs text-destructive">{error}</p>}
    </form>
  )
}
