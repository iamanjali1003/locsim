import { resolve } from "node:path"
import tailwindcss from "@tailwindcss/vite"
import react from "@vitejs/plugin-react"
import { defineConfig } from "vite"

// The Python server serves the built UI from locsim/web (see locsim/server.py).
const SERVER = "http://127.0.0.1:8765"

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      "@": resolve(import.meta.dirname, "./src"),
    },
  },
  build: {
    outDir: "../locsim/web",
    emptyOutDir: true,
    chunkSizeWarningLimit: 800, // served from localhost, so one bundle is fine
  },
  server: {
    // `npm run dev` talks to a running `locsim` server. The Origin header is rewritten because the
    // server only accepts requests that come from its own page.
    proxy: {
      "/api": {
        target: SERVER,
        changeOrigin: true,
        headers: { origin: SERVER },
      },
    },
  },
})
