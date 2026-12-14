// Tiny client for the LocSim JSON API. Every POST returns the new status snapshot.

import type { Status } from "@/lib/types"

export class ApiError extends Error {}

async function request(path: string, body?: unknown): Promise<Status> {
  const response = await fetch(path, {
    method: body === undefined ? "GET" : "POST",
    headers:
      body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  const data = await response.json().catch(() => null)
  if (!response.ok) {
    // FastAPI returns { detail: string } for our errors, or a list for validation errors.
    const detail = data?.detail
    const message = Array.isArray(detail)
      ? detail.map((d: { msg: string }) => d.msg).join("; ")
      : detail
    throw new ApiError(message || `Request failed (${response.status})`)
  }
  return data as Status
}

export const api = {
  status: () => request("/api/status"),
  refresh: () => request("/api/devices/refresh", {}),
  select: (id: string) => request("/api/devices/select", { id }),
  action: (action: string) => request("/api/devices/action", { action }),
  simulate: (latitude: number, longitude: number) =>
    request("/api/location", { latitude, longitude }),
  restore: () => request("/api/location/restore", {}),
}
