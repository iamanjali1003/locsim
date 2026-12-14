// Regenerates the README screenshots in docs/screenshots/ from demo mode (fake devices, no personal data).
//
//   1. locsim --demo --no-browser        (a fresh demo server, default port 8765)
//   2. node scripts/screenshots.mjs      (needs Node 22+ and Google Chrome or Chromium)
//
// Drives headless Chrome over the DevTools protocol, with no npm dependencies.
// Env: LOCSIM_URL (default http://127.0.0.1:8765), CHROME (path to the browser binary).

import { spawn } from "node:child_process"
import { existsSync, mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs"
import { tmpdir } from "node:os"
import { dirname, join } from "node:path"
import { fileURLToPath } from "node:url"

const APP = process.env.LOCSIM_URL ?? "http://127.0.0.1:8765"
const OUT = join(dirname(fileURLToPath(import.meta.url)), "..", "docs", "screenshots")
const DEBUG_PORT = 9333
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms))

function findChrome() {
  const candidates = [
    process.env.CHROME,
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
  ]
  const found = candidates.find((path) => path && existsSync(path))
  if (!found) throw new Error("Chrome not found; set CHROME=/path/to/chrome")
  return found
}

/** POST to the LocSim API, the same way the UI does. */
async function post(path, body = {}) {
  const response = await fetch(APP + path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  })
  if (!response.ok) throw new Error(`${path}: ${(await response.json()).detail}`)
}

/** Minimal DevTools protocol client for one page. */
async function openPage() {
  for (let attempt = 0; attempt < 50; attempt++) {
    try {
      const targets = await (await fetch(`http://127.0.0.1:${DEBUG_PORT}/json/list`)).json()
      const page = targets.find((t) => t.type === "page")
      if (page) {
        const socket = new WebSocket(page.webSocketDebuggerUrl)
        await new Promise((resolve, reject) => {
          socket.onopen = resolve
          socket.onerror = reject
        })
        let nextId = 0
        const waiting = new Map()
        socket.onmessage = (event) => {
          const message = JSON.parse(event.data)
          waiting.get(message.id)?.(message)
          waiting.delete(message.id)
        }
        const send = (method, params = {}) =>
          new Promise((resolve, reject) => {
            const id = ++nextId
            waiting.set(id, (m) => (m.error ? reject(new Error(m.error.message)) : resolve(m.result)))
            socket.send(JSON.stringify({ id, method, params }))
          })
        return { send, close: () => socket.close() }
      }
    } catch {
      // Chrome is still starting
    }
    await sleep(200)
  }
  throw new Error("Couldn't connect to Chrome")
}

/** Waits until the UI has loaded its status and every visible map tile has finished loading. */
async function waitForMap(page) {
  const check = `(() => {
    const tiles = document.querySelectorAll(".leaflet-tile")
    const pending = document.querySelectorAll(".leaflet-tile:not(.leaflet-tile-loaded)")
    return document.querySelector("[data-slot=card]") !== null && tiles.length > 0 && pending.length === 0
  })()`
  for (let waited = 0; waited < 15000; waited += 250) {
    const { result } = await page.send("Runtime.evaluate", { expression: check })
    if (result.value) break
    await sleep(250)
  }
  await sleep(800) // let fade-in animations finish
}

async function capture(page, name, { width, height, scale = 1, mobile = false, dark = false }) {
  await page.send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: scale, mobile })
  await page.send("Emulation.setEmulatedMedia", {
    features: [{ name: "prefers-color-scheme", value: dark ? "dark" : "light" }],
  })
  await page.send("Page.navigate", { url: APP })
  await waitForMap(page)
  const { data } = await page.send("Page.captureScreenshot", { format: "png" })
  writeFileSync(join(OUT, name), Buffer.from(data, "base64"))
  console.log(`  wrote docs/screenshots/${name}`)
}

const profile = mkdtempSync(join(tmpdir(), "locsim-shots-"))
const chrome = spawn(
  findChrome(),
  ["--headless=new", `--remote-debugging-port=${DEBUG_PORT}`, `--user-data-dir=${profile}`, "--hide-scrollbars", "about:blank"],
  { stdio: "ignore" }
)

try {
  mkdirSync(OUT, { recursive: true })
  const page = await openPage()
  const desktop = { width: 1440, height: 900 }

  await post("/api/devices/select", { id: "demo:demo-iphone" })
  await post("/api/location", { latitude: 37.3349, longitude: -122.00902 }) // Apple Park
  await capture(page, "desktop-light.png", desktop)
  await capture(page, "desktop-dark.png", { ...desktop, dark: true })
  await post("/api/location/restore")

  await post("/api/devices/select", { id: "demo:demo-ipad" }) // Developer Mode off in a fresh demo
  await capture(page, "setup-checklist.png", { width: 1440, height: 1000 })

  await post("/api/devices/select", { id: "demo:demo-pixel" })
  await post("/api/location", { latitude: 35.6595, longitude: 139.7005 }) // Shibuya Crossing
  await capture(page, "mobile.png", { width: 390, height: 844, scale: 2, mobile: true })
  await post("/api/location/restore")

  page.close()
} finally {
  await new Promise((resolve) => {
    chrome.once("exit", resolve)
    chrome.kill()
  })
  rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 })
}
