# WellnessVision REST API

WellnessVision is an educational computer-vision demo that performs a first-pass
visual self-check of skin-spot shape/symmetry and upper-body posture. This
document describes the FastAPI conversion of the original CLI application.

> **Educational demo — not a medical device.** A re-check flag is not a
> diagnosis; consult a professional about any health concern.

---

## Table of contents

- [Running the API](#running-the-api)
- [Interactive documentation and CORS](#interactive-documentation-and-cors)
- [Conventions](#conventions)
- [System endpoints](#system-endpoints)
- [Analysis endpoints](#analysis-endpoints)
- [Model endpoints](#model-endpoints)
- [Session endpoints](#session-endpoints)
- [Sample endpoints](#sample-endpoints)
- [Webcam endpoints](#webcam-endpoints)
- [Terminal webcam TUI](#terminal-webcam-tui)
- [Original task → endpoint mapping](#original-task--endpoint-mapping)

---

## Running the API

```bash
cd Backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

uvicorn main:app --reload
# or
python main.py
```

Default base URL: `http://localhost:8000`.
API prefix for all functional endpoints: `/api/v1`.

Run the test suite:

```bash
python -m unittest discover -s tests -t .
```

The original command-line workflow is still available (interactive menu,
`--image`, `--batch`, `--webcam`, `--retrain`, etc.):

```bash
python -m src.cli
python -m src.cli --image data/raw/spot_flag_01.png --no-show
```

---

## Interactive documentation and CORS

| UI | URL |
| :-- | :-- |
| Swagger UI | `http://localhost:8000/docs` |
| ReDoc | `http://localhost:8000/redoc` |
| OpenAPI schema | `http://localhost:8000/openapi.json` |

CORS is enabled for browser clients. Defaults are
`http://localhost:3000`, `http://127.0.0.1:3000`,
`http://localhost:8080` and `http://127.0.0.1:8080`.

Override them with a comma-separated environment variable:

```bash
export WELLNESSVISION_CORS_ORIGINS="https://app.example.com,http://localhost:3000"
```

`WELLNESSVISION_CORS_ORIGINS="*"` allows every origin (credentials are then
disabled automatically, as required by the CORS specification).

---

## Conventions

### Error format

Expected errors return a JSON object:

```json
{
  "detail": "Image path does not exist: data/raw/missing.png",
  "error": "not_found"
}
```

| `error` | HTTP status | Cause |
| :-- | :-- | :-- |
| `not_found` | 404 | Missing image, folder, model record or file. |
| `invalid_input` | 422 | Undecodable image or invalid value from the service layer. |
| `validation_error` | 422 | Pydantic rejected the query/body/form fields. `detail` is a list of field errors. |
| `invalid_key` | 400 | An unknown dictionary key/preset reached the service layer. |
| `internal_error` | 500 | Unexpected server failure. |

Validation error example:

```json
{
  "detail": [
    {
      "type": "literal_error",
      "loc": ["body", "canny_preset"],
      "msg": "Input should be 'low', 'medium' or 'high'",
      "input": "extreme"
    }
  ],
  "error": "validation_error"
}
```

### Data model

Every analysed capture (`AnalysisRecord`) has this shape:

```json
{
  "id": 1,
  "timestamp": "2026-12-08T18:03:50",
  "image": "spot_flag_02.png",
  "dimensions": [256, 256],
  "threshold_pair": [100, 200],
  "metrics": {
    "foreground_ratio": 0.0938,
    "edge_density": 0.0050,
    "asymmetry": 0.0686,
    "border_irregularity": 0.2525
  },
  "result": {
    "label": 1,
    "label_name": "High Asymmetry / Re-check Recommended",
    "probability": 0.9990,
    "recapture": false
  },
  "tags": ["high-asymmetry", "irregular-border"],
  "batch_id": null
}
```

- `label = 0` → Clear / Normal Framing
- `label = 1` → High Asymmetry / Re-check Recommended or Needs Re-capture
- `tags` are derived from the metrics and the model result:
  `clear-framing`, `high-asymmetry`, `irregular-border`,
  `high-edge-density`, `model-flagged`, `needs-recapture`.

---

## System endpoints

### 1. `GET /`

Landing/discovery document listing the service version, docs links and endpoint
groups.

**Request**

```bash
curl http://localhost:8000/
```

**Response `200`** (abridged)

```json
{
  "service": "WellnessVision API",
  "version": "1.0.0",
  "docs": "/docs",
  "redoc": "/redoc",
  "openapi": "/openapi.json",
  "api_prefix": "/api/v1",
  "disclaimer": "Educational demo - not a medical device. ...",
  "endpoints": {
    "analysis": ["/api/v1/analysis/image/path", "..."],
    "model": ["/api/v1/model/info", "..."],
    "session": ["/api/v1/session/summary", "..."],
    "samples": ["/api/v1/samples/generate", "..."],
    "system": ["/api/v1/health", "/api/v1/config"]
  }
}
```

### 2. `GET /api/v1/health`

Health check for load balancers, containers and frontend boot checks.

**Request**

```bash
curl http://localhost:8000/api/v1/health
```

**Response `200`**

```json
{
  "status": "ok",
  "service": "WellnessVision API",
  "version": "1.0.0"
}
```

### 3. `GET /api/v1/config`

Returns the pipeline configuration: Canny presets, threshold-study values,
feature names/scales, label names, supported extensions and the disclaimer.

**Request**

```bash
curl http://localhost:8000/api/v1/config
```

**Response `200`**

```json
{
  "feature_names": [
    "foreground_ratio",
    "edge_density",
    "asymmetry",
    "border_irregularity"
  ],
  "feature_scales": {
    "foreground_ratio": 1.0,
    "edge_density": 0.02,
    "asymmetry": 0.15,
    "border_irregularity": 1.0
  },
  "labels": {
    "0": "Clear / Normal Framing",
    "1": "High Asymmetry / Re-check Recommended"
  },
  "recapture_label": "Needs Re-capture (no clear subject found)",
  "canny_presets": {
    "low": [50, 150],
    "medium": [100, 200],
    "high": [150, 250]
  },
  "threshold_test_values": [50, 95, 127, 130],
  "image_extensions": [".bmp", ".jpeg", ".jpg", ".png"],
  "disclaimer": "Educational demo - not a medical device. ..."
}
```

---

## Analysis endpoints

### 4. `POST /api/v1/analysis/image/path`

Analyse an image already stored on the server. Runs the full original pipeline:
load → optional rotation → grayscale + Gaussian blur → Otsu threshold →
Sobel/Prewitt/Canny → metrics → neural classification → session log → optional
stage images and 8-panel grid.

**Request body**

| Field | Type | Required | Default | Description |
| :-- | :-- | :-- | :-- | :-- |
| `path` | string | yes | — | Image path (`.jpg`, `.jpeg`, `.png`, `.bmp`). |
| `rotate` | number | no | `0` | Degrees to rotate before analysis (`+` = counter-clockwise), −360…360. |
| `canny_preset` | string | no | `"medium"` | `low` (50,150), `medium` (100,200), `high` (150,250). |
| `save` | boolean | no | `true` | Write stage PNGs, annotated image and processing grid. |
| `out_dir` | string | no | `data/processed` | Output directory for saved figures. |

```bash
curl -X POST http://localhost:8000/api/v1/analysis/image/path \
  -H "Content-Type: application/json" \
  -d '{
    "path": "data/raw/spot_flag_02.png",
    "rotate": 0,
    "canny_preset": "medium",
    "save": false
  }'
```

**Response `200`**

```json
{
  "id": 1,
  "timestamp": "2026-12-08T18:03:50",
  "image": "spot_flag_02.png",
  "dimensions": [256, 256],
  "threshold_pair": [100, 200],
  "metrics": {
    "foreground_ratio": 0.0938,
    "edge_density": 0.0050,
    "asymmetry": 0.0686,
    "border_irregularity": 0.2525
  },
  "result": {
    "label": 1,
    "label_name": "High Asymmetry / Re-check Recommended",
    "probability": 0.9990,
    "recapture": false
  },
  "tags": ["high-asymmetry", "irregular-border"],
  "batch_id": null,
  "processing": {
    "threshold_used": 135.0,
    "inverted": true,
    "canny_pair": [100, 200],
    "output_files": []
  },
  "disclaimer": "Educational demo - not a medical device. ..."
}
```

When `save=true`, `output_files` contains the written paths, e.g.
`..._gray.png`, `..._blur.png`, `..._binary.png`, `..._sobel.png`,
`..._prewitt.png`, `..._canny.png`, `..._annotated.png`, `..._grid.png`.

**Errors**

- `404 not_found` — image path or output directory does not exist.
- `422 validation_error` — invalid preset/rotation or unsupported extension.
- `422 invalid_input` — file exists but cannot be decoded as an image.

---

### 5. `POST /api/v1/analysis/image/upload`

Multipart equivalent of endpoint 4, intended for frontend file pickers. The
image is decoded in memory with OpenCV.

**Form fields** (`multipart/form-data`)

| Field | Type | Required | Default |
| :-- | :-- | :-- | :-- |
| `file` | file | yes | — |
| `rotate` | number | no | `0` |
| `canny_preset` | string | no | `medium` |
| `save` | boolean | no | `true` |
| `out_dir` | string | no | `data/processed` |

```bash
curl -X POST http://localhost:8000/api/v1/analysis/image/upload \
  -F "file=@data/raw/spot_flag_02.png" \
  -F "rotate=0" \
  -F "canny_preset=medium" \
  -F "save=true"
```

**Response `200`** — same `AnalysisResponse` shape as endpoint 4.

**Errors**

- `400` — uploaded file is empty.
- `422 validation_error` — unsupported extension or invalid form value.
- `422 invalid_input` — bytes cannot be decoded as an image.

---

### 6. `POST /api/v1/analysis/batch`

Analyse every supported image in a folder, store the captures under one batch,
skip undecodable files, and report accuracy on the synthetic ground truth
encoded in filenames (`_clear_` = 0, `_flag_` = 1).

**Request body**

| Field | Type | Required | Default | Description |
| :-- | :-- | :-- | :-- | :-- |
| `folder` | string | yes | — | Folder to scan. |
| `out_dir` | string | no | `data/processed` | Output directory. |
| `save` | boolean | no | `true` | Save stage images/grids for each image. |

```bash
curl -X POST http://localhost:8000/api/v1/analysis/batch \
  -H "Content-Type: application/json" \
  -d '{
    "folder": "data/raw",
    "out_dir": "data/processed",
    "save": false
  }'
```

**Response `200`** (abridged)

```json
{
  "folder": "data/raw",
  "batch_id": 1,
  "total_images": 12,
  "analyzed": 12,
  "skipped": [],
  "accuracy": {"correct": 11, "total": 11, "accuracy": 1.0},
  "records": [
    {
      "id": 1,
      "image": "posture_camera_tilt_12deg.png",
      "result": {
        "label": 1,
        "label_name": "High Asymmetry / Re-check Recommended",
        "probability": 0.9999,
        "recapture": false
      },
      "processing": {
        "threshold_used": 142.0,
        "inverted": true,
        "canny_pair": [100, 200],
        "output_files": []
      }
    }
  ],
  "disclaimer": "Educational demo - not a medical device. ..."
}
```

An empty folder returns `200` with `total_images: 0`, `analyzed: 0` and an
all-zero accuracy object.

**Errors**

- `404 not_found` — folder does not exist.

---

### 7. `POST /api/v1/analysis/frame`

Process one webcam frame with the same pipeline used by the desktop live viewer:
grayscale → Gaussian blur → Canny. Returns the edge density and base64 PNGs of
the edge map and the side-by-side view (`original | edges`).

Continuous camera capture itself cannot be a REST endpoint; the browser should
send frames to this endpoint (or keep using `python -m src.cli --webcam` for the
desktop viewer).

**Form fields** (`multipart/form-data`)

| Field | Type | Required | Default | Description |
| :-- | :-- | :-- | :-- | :-- |
| `file` | file | yes | — | One frame image. |
| `low` | integer | no | `100` | Canny low hysteresis threshold (0…255). Reversed thresholds are swapped. |
| `high` | integer | no | `200` | Canny high hysteresis threshold (0…255). |
| `blur_kernel` | integer | no | `5` | Odd Gaussian kernel size (1…31). |

```bash
curl -X POST http://localhost:8000/api/v1/analysis/frame \
  -F "file=@data/raw/spot_clear_01.png" \
  -F "low=80" \
  -F "high=160" \
  -F "blur_kernel=5"
```

**Response `200`**

```json
{
  "low": 80,
  "high": 160,
  "blur_kernel": 5,
  "edge_density": 0.005279541015625,
  "width": 256,
  "height": 256,
  "edges_base64": "iVBORw0KGgoAAAANSUhEUg...",
  "view_base64": "iVBORw0KGgoAAAANSUhEUg..."
}
```

Base64 values decode to PNG images and are ready for a
`data:image/png;base64,...` URL.

**Errors**

- `400` — uploaded frame is empty.
- `422 validation_error` — invalid form values/extension.
- `422 invalid_input` — frame cannot be decoded.

---

## Model endpoints

### 8. `GET /api/v1/model/info`

Describe the NumPy network, its features, labels, presets, cache state and
whether the weights file exists.

```bash
curl http://localhost:8000/api/v1/model/info
```

**Response `200`**

```json
{
  "architecture": "4 inputs -> 8 ReLU hidden units -> 1 sigmoid output",
  "feature_names": [
    "foreground_ratio",
    "edge_density",
    "asymmetry",
    "border_irregularity"
  ],
  "feature_scales": {
    "foreground_ratio": 1.0,
    "edge_density": 0.02,
    "asymmetry": 0.15,
    "border_irregularity": 1.0
  },
  "labels": {
    "0": "Clear / Normal Framing",
    "1": "High Asymmetry / Re-check Recommended"
  },
  "recapture_label": "Needs Re-capture (no clear subject found)",
  "canny_presets": {
    "low": [50, 150],
    "medium": [100, 200],
    "high": [150, 250]
  },
  "disclaimer": "Educational demo - not a medical device. ...",
  "model_path": "/.../Backend/data/processed/model_weights.npz",
  "model_file_exists": true,
  "model_loaded": true,
  "parameters": {"n_features": 4, "n_hidden": 8, "n_outputs": 1}
}
```

### 9. `POST /api/v1/model/retrain`

Retrain the neural network from scratch. The server rebuilds the training set by
running the real image pipeline over synthetic spot/posture captures, trains the
network, writes `training_loss.png`, replaces the in-memory model and optionally
caches the weights.

**Request body**

| Field | Type | Required | Default | Description |
| :-- | :-- | :-- | :-- | :-- |
| `n_samples` | integer | no | `400` | Synthetic captures (20…10000). |
| `epochs` | integer | no | `3000` | Gradient-descent epochs (10…100000). |
| `seed` | integer | no | `0` | Dataset/split seed. |
| `save` | boolean | no | `true` | Persist weights to `data/processed/model_weights.npz`. |
| `verbose` | boolean | no | `false` | Print epoch losses. |

```bash
curl -X POST http://localhost:8000/api/v1/model/retrain \
  -H "Content-Type: application/json" \
  -d '{"n_samples": 400, "epochs": 3000, "seed": 0, "save": true}'
```

**Response `200`** (loss list abridged)

```json
{
  "train_accuracy": 1.0,
  "val_accuracy": 0.9875,
  "n_train": 320,
  "n_val": 80,
  "final_loss": 0.0213,
  "losses": [0.6931, 0.6120, "... 3000 values ...", 0.0213],
  "saved": true,
  "model_path": "/.../Backend/data/processed/model_weights.npz"
}
```

> Training 3000 epochs with the default 400 samples takes a few seconds.

**Errors**

- `422 validation_error` — sample/epoch bounds violated.

### 10. `POST /api/v1/model/classify`

Apply the quality gate and neural network directly to four precomputed metrics,
without running the image pipeline. Useful for what-if exploration or clients
that already extracted metrics.

**Request body**

| Field | Type | Required | Range |
| :-- | :-- | :-- | :-- |
| `foreground_ratio` | number | yes | 0…1 |
| `edge_density` | number | yes | 0…1 |
| `asymmetry` | number | yes | 0…1 |
| `border_irregularity` | number | yes | 0…1 |

```bash
curl -X POST http://localhost:8000/api/v1/model/classify \
  -H "Content-Type: application/json" \
  -d '{
    "foreground_ratio": 0.1,
    "edge_density": 0.01,
    "asymmetry": 0.01,
    "border_irregularity": 0.1
  }'
```

**Response `200`**

```json
{
  "label": 0,
  "label_name": "Clear / Normal Framing",
  "probability": 0.0002,
  "recapture": false,
  "tags": ["clear-framing"]
}
```

Quality-gate example (`foreground_ratio` below 0.005 or above 0.90):

```json
{
  "label": 1,
  "label_name": "Needs Re-capture (no clear subject found)",
  "probability": 1.0,
  "recapture": true,
  "tags": ["needs-recapture"]
}
```

**Errors**

- `422 validation_error` — a metric is outside 0…1.

---

## Session endpoints

The API keeps one in-memory `SessionStore`, exactly like a single CLI run.
Every successful analysis appends a record; `DELETE /api/v1/session/` starts a
fresh session.

### 11. `GET /api/v1/session/summary`

Aggregate statistics for the current session.

```bash
curl http://localhost:8000/api/v1/session/summary
```

**Response `200`**

```json
{
  "total": 1,
  "clear": 0,
  "flagged": 1,
  "recapture": 0,
  "mean_probability": 0.9990,
  "tag_counts": {"high-asymmetry": 1, "irregular-border": 1},
  "unique_images": 1,
  "batches": 0
}
```

`clear + flagged + recapture = total`. `flagged` counts records whose stored
label is 1, excluding re-capture records from the `recapture` count.

### 12. `GET /api/v1/session/records`

List analysed captures in chronological order.

**Query parameters**

| Name | Type | Required | Description |
| :-- | :-- | :-- | :-- |
| `tag` | string | no | Keep records containing this tag. |
| `flagged` | boolean | no | `true` keeps records whose stored label is 1. |
| `recapture` | boolean | no | `true` keeps re-captures, `false` excludes them. |
| `limit` | integer | no | Keep only the latest N matches (1…10000). |

```bash
curl "http://localhost:8000/api/v1/session/records?tag=high-asymmetry&limit=5"
```

**Response `200`**

```json
{
  "total": 1,
  "records": [
    {
      "id": 1,
      "timestamp": "2026-12-08T18:03:50",
      "image": "spot_flag_02.png",
      "dimensions": [256, 256],
      "threshold_pair": [100, 200],
      "metrics": {
        "foreground_ratio": 0.0938,
        "edge_density": 0.0050,
        "asymmetry": 0.0686,
        "border_irregularity": 0.2525
      },
      "result": {
        "label": 1,
        "label_name": "High Asymmetry / Re-check Recommended",
        "probability": 0.9990,
        "recapture": false
      },
      "tags": ["high-asymmetry", "irregular-border"],
      "batch_id": null
    }
  ]
}
```

**Errors**

- `422 validation_error` — invalid `limit` or boolean value.

### 13. `GET /api/v1/session/records/{record_id}`

Fetch one record by id.

```bash
curl http://localhost:8000/api/v1/session/records/1
```

**Response `200`** — one `AnalysisRecord`.

**Errors**

- `404` — record id not found.

### 14. `GET /api/v1/session/tags`

List every unique wellness tag seen in the session.

```bash
curl http://localhost:8000/api/v1/session/tags
```

```json
{
  "count": 2,
  "tags": ["high-asymmetry", "irregular-border"]
}
```

### 15. `GET /api/v1/session/images`

List unique image names analysed in the session.

```bash
curl http://localhost:8000/api/v1/session/images
```

```json
{
  "count": 1,
  "images": ["spot_flag_02.png"]
}
```

### 16. `GET /api/v1/session/batches`

List folder batches opened in the session.

```bash
curl http://localhost:8000/api/v1/session/batches
```

```json
{
  "count": 1,
  "batches": [
    {"batch_id": 1, "label": "folder:data/raw", "record_ids": [1, 2, 3]}
  ]
}
```

### 17. `POST /api/v1/session/export/json`

Write the session log as JSON (the original `session_log.json`).

**Request body**

| Field | Type | Required | Default |
| :-- | :-- | :-- | :-- |
| `path` | string | no | `data/processed/session_log.json` |

```bash
curl -X POST http://localhost:8000/api/v1/session/export/json \
  -H "Content-Type: application/json" \
  -d '{"path": "data/processed/session_log.json"}'
```

**Response `200`**

```json
{
  "format": "json",
  "path": "data/processed/session_log.json",
  "record_count": 1
}
```

### 18. `POST /api/v1/session/export/csv`

Write the session log as CSV (the original `session_log.csv`). Same body and
response as endpoint 17 with `"format": "csv"`.

```bash
curl -X POST http://localhost:8000/api/v1/session/export/csv \
  -H "Content-Type: application/json" \
  -d '{}'
```

### 19. `GET /api/v1/session/export/json`

Regenerate the JSON export at the default path and download it as
`session_log.json`.

```bash
curl -OJ http://localhost:8000/api/v1/session/export/json
```

**Response `200`** — `application/json` file attachment.

### 20. `GET /api/v1/session/export/csv`

Regenerate the CSV export and download it as `session_log.csv`.

```bash
curl -OJ http://localhost:8000/api/v1/session/export/csv
```

**Response `200`** — `text/csv` file attachment.

### 21. `POST /api/v1/session/charts`

Generate `metrics_by_image.png` and `session_trend.png` from the current
records (the CLI's finish-session charts).

**Request body**

| Field | Type | Required | Default |
| :-- | :-- | :-- | :-- |
| `out_dir` | string | no | `data/processed` |

```bash
curl -X POST http://localhost:8000/api/v1/session/charts \
  -H "Content-Type: application/json" \
  -d '{"out_dir": "data/processed"}'
```

**Response `200`**

```json
{
  "paths": [
    "data/processed/metrics_by_image.png",
    "data/processed/session_trend.png"
  ]
}
```

An empty session returns `{"paths": []}`.

### 22. `DELETE /api/v1/session/`

Start a fresh session: clears in-memory records, batches and tags and resets the
start timestamp.

```bash
curl -X DELETE http://localhost:8000/api/v1/session/
```

**Response `200`**

```json
{
  "message": "Session cleared.",
  "started_at": "2026-12-08T18:10:00"
}
```

---

## Sample endpoints

### 23. `POST /api/v1/samples/generate`

Regenerate the synthetic demo captures (clear/flagged spots and postures plus
the 12-degree camera-tilt photo) with ground truth encoded in the filenames.

**Request body**

| Field | Type | Required | Default |
| :-- | :-- | :-- | :-- |
| `out_dir` | string | no | `data/raw` |
| `seed` | integer | no | `2024` |

```bash
curl -X POST http://localhost:8000/api/v1/samples/generate \
  -H "Content-Type: application/json" \
  -d '{"out_dir": "data/raw", "seed": 2024}'
```

**Response `200`**

```json
{
  "out_dir": "data/raw",
  "count": 12,
  "paths": [
    "data/raw/spot_clear_01.png",
    "data/raw/spot_clear_02.png",
    "...",
    "data/raw/posture_camera_tilt_12deg.png"
  ]
}
```

### 24. `GET /api/v1/samples/images`

List the supported images in a folder (defaults to `data/raw`). This exposes the
same `list_images` helper used by batch analysis.

**Query parameters**

| Name | Type | Required | Default |
| :-- | :-- | :-- | :-- |
| `folder` | string | no | `data/raw` |

```bash
curl "http://localhost:8000/api/v1/samples/images?folder=data/raw"
```

**Response `200`**

```json
{
  "folder": "data/raw",
  "count": 12,
  "images": [
    "data/raw/posture_camera_tilt_12deg.png",
    "data/raw/posture_clear_01.png",
    "..."
  ]
}
```

**Errors**

- `404 not_found` — folder does not exist.

---

## Webcam endpoints

The FastAPI backend owns the OpenCV camera controller. The terminal TUI
(`python -m src.tui`) asks the backend to open a camera, polls it for frames and
submits captures for analysis through the *same* pipeline used by the upload
endpoint — so webcam captures land in the session store and share the metrics,
labels, tags and disclaimer.

### 25. `GET /api/v1/webcam/devices`

List the webcam devices (OpenCV indices) the backend could open.

**Response `200`**

```json
{
  "devices": [0, 1]
}
```

**Errors**

- `503` — no camera could be opened (handled per device below).

---

### 26. `POST /api/v1/webcam/start`

Start a webcam session and grab an initial frame.

**Request body**

| Field | Type | Required | Default | Description |
| :-- | :-- | :-- | :-- | :-- |
| `device_index` | integer | no | `0` | OpenCV camera index to use (`ge=0`). |
| `width` | integer | no | `640` | Requested frame width (`ge=8`, `le=4000`). |
| `height` | integer | no | `480` | Requested frame height (`ge=8`, `le=3000`). |
| `canny_preset` | string | no | `"medium"` | Canny preset (`low` \| `medium` \| `high`). |
| `rotate` | number | no | `0.0` | Rotation applied on capture (`ge=-360`, `le=360`). |
| `save` | boolean | no | `false` | Write processed stage images for the capture. |

```bash
curl -X POST http://localhost:8000/api/v1/webcam/start \
  -H "Content-Type: application/json" \
  -d '{"device_index": 0, "width": 640, "height": 480, "canny_preset": "medium", "rotate": 0.0, "save": false}'
```

**Response `200`**

```json
{
  "session_id": "9f2b...",
  "device_index": 0,
  "status": "running",
  "width": 640,
  "height": 480
}
```

**Errors**

- `422 validation_error` — invalid body values.
- `503 service_unavailable` — the requested camera could not be opened.

---

### 27. `GET /api/v1/webcam/frame`

Return the latest frame of a webcam session as a base64-encoded JPEG data URL.

**Query parameters**

| Name | Type | Required | Description |
| :-- | :-- | :-- | :-- |
| `session_id` | string | yes | Webcam session identifier. |

**Response `200`**

```json
{
  "session_id": "9f2b...",
  "device_index": 0,
  "status": "running",
  "width": 640,
  "height": 480,
  "timestamp": "",
  "image": "data:image/jpeg;base64,/9j/4AAQ..."
}
```

**Errors**

- `404 not_found` — no running session with that id.

---

### 28. `POST /api/v1/webcam/capture`

Capture a frame (either the session's latest frame or an explicit base64 frame)
and run it through the existing analysis pipeline (grayscale → blur → Canny →
metrics → neural classification).

**Request body**

| Field | Type | Required | Default | Description |
| :-- | :-- | :-- | :-- | :-- |
| `session_id` | string | yes | — | Webcam session that produced the frame. |
| `frame_b64` | string | no | `null` | Base64 JPEG frame (data URL or raw base64); defaults to the session frame. |
| `filename` | string | no | `"webcam_capture.png"` | Stored image name. |
| `rotate` | number | no | `0.0` | Rotation applied before analysis. |
| `canny_preset` | string | no | `"medium"` | Canny preset (`low` \| `medium` \| `high`). |
| `save` | boolean | no | `false` | Write processed stage images for the capture. |

```bash
curl -X POST http://localhost:8000/api/v1/webcam/capture \
  -H "Content-Type: application/json" \
  -d '{
        "session_id": "9f2b...",
        "frame_b64": "data:image/jpeg;base64,/9j/4AAQ...",
        "filename": "webcam_capture.png",
        "rotate": 0.0,
        "canny_preset": "medium",
        "save": false
      }'
```

**Response `200`**

```json
{
  "session_id": "9f2b...",
  "analysis": {
    "id": 42,
    "timestamp": "2026-12-08T19:29:09",
    "image": "webcam_capture.png",
    "dimensions": [480, 640],
    "threshold_pair": [100, 200],
    "metrics": {
      "foreground_ratio": 0.28,
      "edge_density": 0.05,
      "asymmetry": 0.61,
      "border_irregularity": 1.0
    },
    "result": {
      "label": 1,
      "label_name": "High Asymmetry / Re-check Recommended",
      "probability": 1.0,
      "recapture": false
    },
    "tags": ["high-asymmetry", "high-edge-density"],
    "batch_id": null,
    "processing": {
      "threshold_used": 78.0,
      "inverted": false,
      "canny_pair": [100, 200],
      "output_files": []
    },
    "disclaimer": "Educational demo - not a medical device. ..."
  }
}
```

**Errors**

- `404 not_found` — no running session with that id.

---

### 29. `POST /api/v1/webcam/stop`

Release a webcam session and its camera.

**Request body**

| Field | Type | Required | Description |
| :-- | :-- | :-- | :-- |
| `session_id` | string | yes | Webcam session to stop. |

```bash
curl -X POST http://localhost:8000/api/v1/webcam/stop \
  -H "Content-Type: application/json" \
  -d '{"session_id": "9f2b..."}'
```

**Response `200`**

```json
{
  "session_id": "9f2b...",
  "status": "stopped"
}
```

**Errors**

- `404 not_found` — session not found.

---

## Terminal webcam TUI

The webcam workflow is fully usable from a terminal — no browser, no `cv2.imshow`
window, no GUI toolkit:

```bash
python -m src.tui                       # default: localhost:8000, camera 0, preset medium
python -m src.tui --host 127.0.0.1 --port 8000 \
       --device 0 --preset high --rotate -12
```

Controls:

| Key | Action |
| :-- | :-- |
| `s` / Enter | Start the webcam session (list devices first; pick a camera with its number). |
| `c` | Capture the current frame and run the analysis. |
| `r` | Retake (back to live preview, keep the same session). |
| `q` | Quit and release the camera. |

The TUI renders frames as ANSI half-block art using TrueColor when supported
(`COLORTERM`/`TERM` capability) and falls back to an ASCII luminance ramp
otherwise.

---

## Original task → endpoint mapping

| # | Original functionality (location) | REST endpoint(s) |
| :-- | :-- | :-- |
| 1 | Single image analysis — `main.analyze_path`, `annotate`, `save_outputs`, `src/segmentation_edges.analyze_image`, `classify_metrics` | `POST /api/v1/analysis/image/path` (server path) and `POST /api/v1/analysis/image/upload` (browser upload) |
| 2 | Batch folder analysis + sample accuracy — `main.analyze_folder`, `list_images`, `evaluate_on_samples` | `POST /api/v1/analysis/batch`, `GET /api/v1/samples/images` |
| 3 | Live webcam mode — `src/webcam_realtime.run_webcam` / `process_frame` | `POST /api/v1/analysis/frame` (one frame; continuous capture remains client-side/desktop) |
| 4 | Retrain the neural network — `main.load_model(retrain=True)`, `neural_classifier.train_default_model` | `POST /api/v1/model/retrain` |
| 5 | Model status / feature configuration — `neural_classifier` constants | `GET /api/v1/model/info`, `GET /api/v1/config` |
| 6 | Classify precomputed metrics — `neural_classifier.classify_metrics` | `POST /api/v1/model/classify` |
| 7 | Session summary — `main.finish_session`, `SessionStore.summary` | `GET /api/v1/session/summary` |
| 8 | Session records/history — `SessionStore.records`, `latest`, `flagged`, `by_tag` | `GET /api/v1/session/records`, `GET /api/v1/session/records/{id}` |
| 9 | Unique images/tags/batches — `SessionStore.unique_images`, `unique_tags`, `batches` | `GET /api/v1/session/images`, `GET /api/v1/session/tags`, `GET /api/v1/session/batches` |
| 10 | JSON/CSV export — `SessionStore.save_json`, `export_csv` | `POST /api/v1/session/export/json`, `POST /api/v1/session/export/csv`, `GET /api/v1/session/export/json`, `GET /api/v1/session/export/csv` |
| 11 | Session charts — `visualizer.save_session_charts` | `POST /api/v1/session/charts` |
| 12 | Fresh session per launch — `SessionStore()` | `DELETE /api/v1/session/` |
| 13 | Generate sample images — `main.ensure_samples`, `sample_generator.write_sample_images` | `POST /api/v1/samples/generate` |
| 14 | Interactive CLI / argparse entry point — old `main.py` | Preserved as `python -m src.cli`; new web entry point is `main:app` |
| 15 | Live webcam via terminal TUI — new `src/webcam` manager, `src/tui` client + renderer | `GET /api/v1/webcam/devices`, `POST /api/v1/webcam/start`, `GET /api/v1/webcam/frame`, `POST /api/v1/webcam/capture`, `POST /api/v1/webcam/stop` (analysis reuses `POST /api/v1/analysis/frame` pipeline) |

### Notes on preservation

- The image pipeline, metrics, neural network, tag rules, session store,
  sample generator and visualisations were **not rewritten**; they remain in
  `src/preprocessing.py`, `src/segmentation_edges.py`,
  `src/neural_classifier.py`, `src/analytics_storage.py`,
  `src/visualizer.py` and `src/sample_generator.py`.
- The former `main.py` workflow helpers now live in
  `src/services/analysis_service.py` and are shared by the API and the
  preserved CLI (`src/cli.py`).
- The API adds only the HTTP layer: Pydantic validation, routers, serializers,
  error handlers and CORS. No new domain behaviour was introduced.
