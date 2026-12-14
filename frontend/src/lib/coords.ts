// Coordinate helpers: validation, formatting, and parsing whatever people paste.

import type { LatLng } from "@/lib/types"

export function isValid(lat: number, lng: number): boolean {
  return (
    Number.isFinite(lat) &&
    Number.isFinite(lng) &&
    Math.abs(lat) <= 90 &&
    Math.abs(lng) <= 180
  )
}

export function format(value: number, digits = 6): string {
  return value.toFixed(digits)
}

export function formatLatLng({ lat, lng }: LatLng, digits = 6): string {
  return `${format(lat, digits)}, ${format(lng, digits)}`
}

/** Wraps a longitude into [-180, 180] (the map lets you scroll past the date line). */
export function wrapLng(lng: number): number {
  return ((((lng + 180) % 360) + 360) % 360) - 180
}

/**
 * Finds a latitude/longitude pair in pasted text. Understands:
 *   "37.33182, -122.03118"   "37.33182 -122.03118"   "48.8584;2.2945"
 *   Google Maps links ".../@37.33,-122.03,17z"  and  "?q=37.33,-122.03"
 */
export function parseLatLng(text: string): LatLng | null {
  const patterns = [
    /@(-?\d+(?:\.\d+)?),\s*(-?\d+(?:\.\d+)?)/,
    /[?&](?:q|ll|query)=(-?\d+(?:\.\d+)?),\s*(-?\d+(?:\.\d+)?)/,
    // A bare pair must be the whole text, so addresses like "45 8th Ave" stay searches.
    /^\s*(-?\d{1,3}(?:\.\d+)?)\s*[,;\s]\s*(-?\d{1,3}(?:\.\d+)?)\s*$/,
  ]
  for (const pattern of patterns) {
    const match = text.match(pattern)
    if (!match) continue
    const lat = Number(match[1])
    const lng = Number(match[2])
    return isValid(lat, lng) ? { lat, lng } : null
  }
  return null
}
