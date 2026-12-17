# Contributing to LocSim

How to set up a development environment, run the tests, work on the UI and regenerate the screenshots.

## Backend

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"            # Intel Mac: add  -c constraints-intel-mac.txt
pytest                             # unit tests, no phone needed
locsim --demo --debug              # run with fake devices
```

## Frontend

The frontend needs Node.js 20.19+.

```bash
locsim --demo --no-browser         # terminal 1: the API on port 8765
cd frontend
npm install
npm run dev                        # terminal 2: Vite dev server with hot reload; proxies /api to 8765
npm run lint
npm run build                      # writes the production UI to ../locsim/web (commit it)
```

Add more shadcn/ui components with `npx shadcn@latest add <component>`. Icons come from `lucide-react`.

## Screenshots

```bash
locsim --demo --no-browser         # a fresh demo server
node scripts/screenshots.mjs       # rewrites docs/screenshots/*.png (needs Google Chrome)
```

## Continuous integration

`.github/workflows/ci.yml` runs the tests on Python 3.9, 3.12 and 3.13, and lints and builds the UI.

## Adding a new platform

To support a new kind of device, follow [Adding a new platform](docs/architecture.md#adding-a-new-platform).
The rest of [Architecture](docs/architecture.md) explains how the code fits together.

---

[← Back to the README](README.md)
