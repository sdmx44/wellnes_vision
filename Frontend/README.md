# WellnessVision Frontend

WellnessVision is an educational computer-vision demo that performs a first-pass
visual self-check of **skin-spot shape and symmetry** and **upper-body posture
and shoulder alignment**. This repository contains the Next.js App Router
frontend: a landing page plus a functional analysis dashboard backed by the
FastAPI service in `../Backend`.

> **Educational demo — not a medical device.** A re-check flag is not a
> diagnosis; consult a professional about any health concern.

## Stack

- Next.js 16 (App Router, Turbopack) and React 19
- TypeScript and Tailwind CSS v4
- Axios for the FastAPI REST client
- Lucide icons and Motion for the existing landing-page animations

The original visual identity is preserved: semantic light/dark theme tokens, the
`ThemeProvider`, Geist fonts, grid backgrounds, hero orbital animations, bordered
card grids, and the existing Navbar/Footer styling.

## Routes

| Route        | Description                                                                 |
| ------------ | --------------------------------------------------------------------------- |
| `/`          | Landing page: hero, pipeline features, how it works, analysis types, technology, outcomes and CTA. |
| `/dashboard` | Upload, analysis settings, status/metrics results and session analytics.   |

There is **no authentication**: `/auth`, login, registration, password recovery,
tokens and protected routes have been removed.

## Dashboard

- Upload JPG, PNG or BMP with click-to-browse or drag-and-drop (20 MB limit).
- Choose **Skin Spot** or **Posture** presentation guidance.
- Apply optional rotation correction from −360° to +360°.
- Select a Canny preset: low (50/150), medium (100/200) or high (150/250).
- Run the multipart upload analysis with loading, error and invalid-response
  handling.
- View the original image, Clear / Re-check Recommended / Needs Re-capture
  status, model probability, the four metrics and processing details.
- Review session summary, recent captures, status distribution, and download the
  backend-generated JSON/CSV session exports.
- Start a fresh backend session with **New session**.

The analysis type is a dashboard presentation choice. The FastAPI service uses
one shared OpenCV + neural-network pipeline for both skin-spot and posture
photos.

## API integration

Configure the FastAPI origin with:

```bash
# .env.local (see .env.example)
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

`api/config.ts` centralises the base URL and `/api/v1` prefix; components never
hardcode API URLs. `api/conf_global/axios.ts` is the shared Axios instance and
`api/wellnessvision.ts` contains typed service functions and FastAPI error
normalisation. No auth headers, cookies or tokens are used.

### Endpoints used by the dashboard

| Method | Endpoint | Purpose |
| ------ | -------- | ------- |
| `GET`  | `/api/v1/health` | Service online/offline indicator. |
| `GET`  | `/api/v1/config` | Canny presets and disclaimer. |
| `POST` | `/api/v1/analysis/image/upload` | Multipart image analysis (the core workflow). |
| `GET`  | `/api/v1/session/summary` | Session totals, clear/flagged/re-capture counts. |
| `GET`  | `/api/v1/session/records` | Recent capture history. |
| `DELETE` | `/api/v1/session/` | Start a fresh backend session. |
| `GET`  | `/api/v1/session/export/json` | Download the session log as JSON. |
| `GET`  | `/api/v1/session/export/csv` | Download the session log as CSV. |

### Backend endpoints intentionally not integrated

These exist in the FastAPI API documentation but are outside the dashboard's
scope. They are documented here so the gap is explicit:

- `POST /api/v1/analysis/image/path` — server-side path analysis. A browser
  upload uses the multipart endpoint instead.
- `POST /api/v1/analysis/batch` — batch folder analysis; the dashboard handles
  one image at a time.
- `POST /api/v1/analysis/frame` — single webcam frame processing; continuous
  capture remains a desktop/CLI workflow.
- `GET /api/v1/model/info`, `POST /api/v1/model/retrain`,
  `POST /api/v1/model/classify` — model administration and metric scoring.
- `GET /api/v1/session/records/{id}`, `/session/tags`, `/session/images`,
  `/session/batches` — additional session filters. The records endpoint already
  supplies everything the history view renders.
- `POST /api/v1/session/export/json`, `POST /api/v1/session/export/csv` — the
  dashboard uses the download-oriented `GET` variants.
- `POST /api/v1/session/charts` — server-side matplotlib charts.
- `POST /api/v1/samples/generate`, `GET /api/v1/samples/images` — synthetic
  sample management.

Swagger UI is available at `http://localhost:8000/docs` and the OpenAPI schema at
`http://localhost:8000/openapi.json` while the backend is running. The footer and
dashboard link to these URLs through the central API config.

## Terminal webcam workflow

The dashboard ships a **Terminal webcam** panel that launches the existing
terminal TUI (`python -m src.tui`) in a new terminal window on the local machine.
The browser never touches camera devices and no preview is rendered in the
dashboard; the TUI owns preview, capture, retake and analysis.

### How it works

1. The Next.js app exposes a local launcher route:
   `GET /api/webcam/launch` and `POST /api/webcam/launch`
   (same origin as the frontend, e.g. `http://localhost:3000/api/webcam/launch`).
2. The launcher validates the request (loopback host only, same-origin check,
   JSON content type, strict allowlist of `device_index` / `preset` / `rotate`).
3. It spawns a supported terminal emulator (detected via an allowlist) running:
   `cd <Backend> && exec python -m src.tui --host 127.0.0.1 --port 8000 …`.
4. The TUI renders the live frame preview, captures with `c`, retakes with `r`
   and runs the analysis through the FastAPI backend; results land in the
   backend session store.

### Dashboard usage

- The **Launch Terminal Webcam** button becomes enabled when the local launcher
  and the FastAPI backend are reachable; **Check connection** re-probes both.
- After capturing in the terminal, use **Refresh session history** (or the
  Session Analytics **Refresh** button) to pull the new capture into the
  dashboard.
- Browser uploads (Step 01) and terminal captures (Step 02) share the same
  FastAPI pipeline and session store.

### Security properties

- Launcher binds to loopback only and rejects cross-origin requests
  (`Origin` / `referer` must match the local host).
- Only a fixed allowlist of terminal emulators and TUI arguments is used; no
  arbitrary commands are accepted or executed.

### Troubleshooting

- `No supported terminal emulator found` → install a supported terminal
  (e.g. `sudo apt install gnome-terminal`) or pick an alternative.
- Launcher/backend unavailable → start the backend (`uvicorn main:app --reload`)
  and make sure the TUI dependencies are installed
  (`pip install -r ../Backend/requirements.txt`).
- `A webcam terminal session is already running` → quit the running TUI (`q`)
  and launch again.

## Project structure

```text
api/
  config.ts                 # base URL + /api/v1 helpers
  conf_global/axios.ts      # shared Axios client (no auth)
  wellnessvision.ts         # typed services, response guards, ApiError
app/
  page.tsx                  # landing page composition
  dashboard/
    page.tsx                # /dashboard route shell
    _components/            # upload, results, status badge, analytics
    _lib/format.ts          # percent/size/timestamp/error formatting
  _components/              # Navbar, Footer, theme, landing sections
  _lib/theme.ts             # persisted light/dark theme
  globals.css               # preserved tokens and hero animations
```

## Local development

Start the FastAPI backend first:

```bash
cd ../Backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Then start the frontend:

```bash
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) and the dashboard at
[http://localhost:3000/dashboard](http://localhost:3000/dashboard).

The backend's default CORS allow-list includes `http://localhost:3000`.

## Scripts

```bash
npm run dev     # development server
npm run lint    # ESLint
npm run build   # production build + TypeScript check
npm start       # serve the production build
```
