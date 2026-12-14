// Places: a few quick picks, recently used locations, and search through OpenStreetMap Nominatim.

import type { LatLng } from "@/lib/types"

export interface Place extends LatLng {
  name: string
  detail?: string
}

export const QUICK_PICKS: Place[] = [
  {
    name: "Apple Park",
    detail: "Cupertino, USA",
    lat: 37.3349,
    lng: -122.00902,
  },
  {
    name: "Googleplex",
    detail: "Mountain View, USA",
    lat: 37.42199,
    lng: -122.08405,
  },
  { name: "Times Square", detail: "New York, USA", lat: 40.758, lng: -73.9855 },
  { name: "Big Ben", detail: "London, UK", lat: 51.500729, lng: -0.124625 },
  {
    name: "Eiffel Tower",
    detail: "Paris, France",
    lat: 48.85837,
    lng: 2.294481,
  },
  {
    name: "Shibuya Crossing",
    detail: "Tokyo, Japan",
    lat: 35.6595,
    lng: 139.7005,
  },
  {
    name: "India Gate",
    detail: "New Delhi, India",
    lat: 28.612912,
    lng: 77.22951,
  },
  {
    name: "Sydney Opera House",
    detail: "Sydney, Australia",
    lat: -33.856784,
    lng: 151.215297,
  },
]

// ---------------------------------------------------------------- recent locations (this browser only)

const RECENT_KEY = "locsim.recent"
const RECENT_MAX = 6

export function loadRecent(): LatLng[] {
  try {
    return JSON.parse(localStorage.getItem(RECENT_KEY) ?? "[]")
  } catch {
    return []
  }
}

export function rememberRecent(point: LatLng): LatLng[] {
  const same = (p: LatLng) =>
    Math.abs(p.lat - point.lat) < 1e-6 && Math.abs(p.lng - point.lng) < 1e-6
  const list = [point, ...loadRecent().filter((p) => !same(p))].slice(
    0,
    RECENT_MAX
  )
  try {
    localStorage.setItem(RECENT_KEY, JSON.stringify(list))
  } catch {
    // storage unavailable (private mode): recents just aren't kept
  }
  return list
}

// ---------------------------------------------------------------- search

interface NominatimResult {
  lat: string
  lon: string
  name?: string
  display_name: string
}

/**
 * Looks a place up with OpenStreetMap's free Nominatim service. Called only when the user submits
 * a search (no search-as-you-type), as Nominatim's usage policy asks.
 */
export async function searchPlaces(
  query: string,
  signal?: AbortSignal
): Promise<Place[]> {
  const params = new URLSearchParams({
    q: query,
    format: "jsonv2",
    limit: "6",
    "accept-language": navigator.language,
  })
  const response = await fetch(
    `https://nominatim.openstreetmap.org/search?${params}`,
    { signal }
  )
  if (!response.ok) throw new Error(`Search failed (${response.status})`)
  const results: NominatimResult[] = await response.json()
  return results.map((r) => {
    const [first, ...rest] = r.display_name.split(", ")
    return {
      name: r.name || first,
      detail: rest.join(", "),
      lat: Number(r.lat),
      lng: Number(r.lon),
    }
  })
}
