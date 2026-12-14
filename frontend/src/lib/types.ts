// Shapes of the JSON returned by the LocSim server (see locsim/service.py `status()`).

export type StepStatus = "done" | "todo" | "info" | "error"
export type Support = "ok" | "warn" | "error"
export type LogLevel = "info" | "ok" | "warn" | "error"

export interface SetupAction {
  id: string
  label: string
}

export interface SetupStep {
  id: string
  title: string
  status: StepStatus
  detail: string
  instructions: string[]
  actions: SetupAction[]
}

export interface Device {
  id: string
  platform: string
  serial: string
  os: "iOS" | "Android"
  name: string
  model: string
  os_version: string
  connection: "USB" | "Wi-Fi" | "Emulator"
  support: Support
  support_note: string
  setup: SetupStep[]
  ready: boolean
}

export interface PlatformInfo {
  name: string
  label: string
  unavailable: string | null
}

export interface ActiveLocation {
  latitude: number
  longitude: number
  since: number
}

export interface LogEntry {
  time: number
  level: LogLevel
  message: string
}

export interface Status {
  app: { name: string; version: string }
  platforms: PlatformInfo[]
  devices: Device[]
  selected: string | null
  session: { connected: boolean; method: string | null }
  current: ActiveLocation | null
  busy: string | null
  log: LogEntry[]
}

export interface LatLng {
  lat: number
  lng: number
}
