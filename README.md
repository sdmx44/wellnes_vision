# 🏥 WellnessVision — Visual Wellness & Posture / Skin-Boundary Analyzer

**Course:** Multimedia / Introduction to Artificial Intelligence (ANU – Faculty of Computers and Data Science)
**Team size:** 4 members  **Stack:** Python 3.10+, OpenCV, NumPy, Matplotlib

WellnessVision is a Python multimedia application that helps a person do a first-pass **visual self-check** of
(a) a skin spot's *shape* (symmetry and border) and (b) their *upper-body posture* (level shoulders, centred head)
from an uploaded photo or a live webcam. It uses the classical computer-vision pipeline from our labs
(grayscale → Gaussian blur → thresholding → Sobel / Prewitt / Canny) and a small **neural network written from
scratch in NumPy** to turn the measurements into an actionable flag.

> ⚠️ **Educational demo — not a medical device.** WellnessVision never diagnoses anything. A "re-check" flag only
> means a capture looks lopsided or ragged and is worth a second look, a better photo, or a professional opinion.

---

## Quick start

```bash
git clone <YOUR_GITHUB_REPO_URL>
cd WellnessVision
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python main.py                                         # interactive menu
```

Direct commands:

```bash
python main.py --image data/raw/spot_flag_02.png                  # single image
python main.py --batch data/raw --no-show                         # whole folder, save figures only
python main.py --image data/raw/posture_camera_tilt_12deg.png --rotate -12   # straighten a tilted capture
python main.py --webcam                                           # live Canny view (q = quit, s = snapshot)
python main.py --retrain                                          # retrain the neural network
python -m unittest discover -s tests -t .                         # run the 25 unit tests
```

Results (stage images via `cv2.imwrite`, 8-panel grids, `session_log.json/.csv`, charts) go to `data/processed/`.
On the first run the network trains itself in about 5 seconds and caches its weights.

### Menu

| Option | What it does |
| :-- | :-- |
| 1 | Analyse one image (optional rotation to fix camera tilt, choice of Canny preset) |
| 2 | Analyse every image in a folder; prints accuracy for the labelled sample images |
| 3 | Live webcam mode with Canny threshold sliders (`q` quits, `s` saves a snapshot) |
| 4 | Retrain the neural network |
| 5 | Session summary, charts and JSON/CSV export |
| 6 | Regenerate the synthetic sample images |

---

## Project structure

```text
WellnessVision/
├── main.py                    # CLI + interactive menu connecting every module
├── requirements.txt           # opencv-python, numpy, matplotlib
├── data/
│   ├── raw/                   # 12 synthetic sample images (spots, postures, one camera-tilted photo)
│   └── processed/             # generated outputs (git-ignored)
├── docs/figures/              # figures used in this README
├── src/
│   ├── preprocessing.py       # load/inspect, rotate, grayscale + Gaussian blur        (Member 1)
│   ├── webcam_realtime.py     # live Grayscale → Blur → Canny, 'q' to quit             (Member 1)
│   ├── segmentation_edges.py  # threshold, Sobel, Prewitt (filter2D), Canny, metrics   (Member 2)
│   ├── neural_classifier.py   # 2-layer NumPy network: ReLU + Sigmoid, backprop        (Member 3)
│   ├── analytics_storage.py   # session log with dict / list / tuple / set + loops     (Member 3)
│   ├── visualizer.py          # Matplotlib grids, sensitivity plots, session charts    (Member 4)
│   └── sample_generator.py    # synthetic test images with known ground truth
└── tests/                     # unittest suites for every module
```

---

## The 6 exam sections

### 1. Problem Statement

Skin changes and poor posture are both things people can notice early *if* they look consistently — but most people
photograph themselves inconsistently (tilted camera, different lighting) and have no objective yardstick. Dermatology
guidance such as the "ABCDE" rule (Asymmetry, Border, Colour, Diameter, Evolution) and physiotherapy posture
screening (level shoulders, head over the midline) both rest on **visual symmetry and boundary shape**.

**Problem:** automatically and reproducibly measure the *boundary and symmetry* of the subject in an image or webcam
frame, flag captures that look asymmetric or ragged, and reject unusable captures — so a person knows when to
re-take a photo or seek professional advice. We solve it with the exact tools taught in the course, not a black-box model.

### 2. Target Audience

* **Individuals doing home self-monitoring** — people who want a consistent way to track a skin spot or their
  desk-posture over weeks, and a prompt about when to get it checked.
* **Remote / tele-health users** — someone sending a photo to a clinic benefits from a capture-quality gate
  ("Needs Re-capture") before it is sent.
* **Students and instructors** — a transparent, readable example of image fundamentals, edge detection and a
  from-scratch neural network on a healthcare-flavoured problem.

### 3. Data Collection

* **Inputs:** still images (`.jpg`, `.png`, `.bmp`) read with `cv2.imread` (a NumPy `uint8` BGR matrix), or live
  frames from `cv2.VideoCapture`. Each image is inspected for resolution, channels and dtype
  (`load_and_inspect` returns `((width, height), channels, dtype)` as a tuple) and down-scaled to ≤ 640 px.
* **Alignment:** tilted captures are straightened with `getRotationMatrix2D` + `warpAffine` around the image centre.
* **Sample data:** no real patient photos are shipped (privacy and licensing). `src/sample_generator.py` draws
  **synthetic** captures with known ground truth: round vs. lopsided/ragged dark spots on skin-toned backgrounds, and
  level vs. tilted/leaning upper-body silhouettes, all with shading and sensor-like noise.
* **Training data for the network:** 400 synthetic captures (balanced, both kinds) that are pushed through the *same*
  image pipeline, so the network sees real extracted measurements, not hand-typed numbers.
* **Session records:** every analysis is logged in `SessionStore` (nested dictionaries) and exported to JSON / CSV.

### 4. Data Analysis

**Pipeline per image** (`segmentation_edges.analyze_image`):

1. **Grayscale + Gaussian blur** (5×5) suppresses sensor noise before any derivative is taken.
2. **Binary thresholding** (`cv2.threshold`) with Otsu choosing the level; the polarity is picked so the subject is
   the smaller region. Fixed levels 50 / 95 / 127 / 130 are compared in the sensitivity study.
3. **Gradients:** Sobel (`cv2.Sobel` X and Y + `cv2.magnitude`), and Prewitt using hand-built 3×3 NumPy kernels with
   `cv2.filter2D`.
4. **Canny** with presets low (50, 150), medium (100, 200), high (150, 250).
5. **Subject extraction:** the largest connected blob of the binary image is kept; noise specks are discarded.

**Four measurements** feed the neural network:

| Feature | Meaning |
| :-- | :-- |
| `foreground_ratio` | share of the frame occupied by the subject |
| `edge_density` | share of pixels that are Canny edges |
| `asymmetry` | left/right mirror mismatch of the subject (0 = perfectly symmetric) |
| `border_irregularity` | outline length ÷ convex-hull length — roughness of the border |

**Neural network** (`neural_classifier.py`): 4 inputs → 8 ReLU units → 1 sigmoid output, He initialisation, binary
cross-entropy, full-batch gradient descent (3000 epochs, lr 0.5). Backpropagation is verified against a numerical
gradient in the unit tests. Output classes: `0 = Clear / Normal Framing`, `1 = High Asymmetry / Re-check Recommended`.
A **quality gate** runs first: if no subject is found (or it fills > 90 % of the frame) the capture is reported as
**Needs Re-capture** instead of being scored.

**Results** (synthetic data, 320 train / 80 held-out validation captures):

| Measure | Value |
| :-- | :-- |
| Training accuracy | 100 % |
| Validation accuracy | 98.75 % |
| Labelled sample images in `data/raw` | 11 / 11 correct |
| Camera-tilted posture photo, no correction | flagged (asymmetry 0.33) |
| Same photo after `--rotate -12` | **Clear** (p = 0.002) — rotation matters |

Honest caveat: these accuracies describe *synthetic, cleanly separated* images. Real photographs (hair, shadows,
skin texture, uneven light) would be harder and would need real labelled data and clinical validation before any
claim of usefulness.

### 5. Data Visualization

All figures are produced by `src/visualizer.py` (Matplotlib; blue = clear, orange = re-check, a colour-blind-safe pair).

**Processing grid** — Original, Grayscale, Blur, Binary, Sobel, Prewitt, Canny and a histogram with the threshold:

![Processing grid for a lopsided spot](docs/figures/grid_spot_flag_02.png)

**Threshold sensitivity** — the foreground share changes with the fixed threshold, motivating Otsu's automatic choice:

![Threshold sensitivity](docs/figures/threshold_sensitivity.png)

**Canny presets** — stricter presets keep fewer edges:

![Canny presets](docs/figures/canny_presets.png)

**Per-image metrics and neural score** for the whole sample folder:

![Metrics by image](docs/figures/metrics_by_image.png)

**Session trend** and **training loss:**

![Session trend](docs/figures/session_trend.png)
![Training loss](docs/figures/training_loss.png)

More grids: [clear spot](docs/figures/grid_spot_clear_01.png) · [leaning posture](docs/figures/grid_posture_flag_01.png)

### 6. Actionable Outcomes

For every capture the app gives one of three outcomes, each with a concrete next step:

| Outcome | Meaning | What the user should do |
| :-- | :-- | :-- |
| **Clear / Normal Framing** | Symmetric, smooth outline | Keep monitoring; re-photograph with the same framing next time to compare |
| **High Asymmetry / Re-check Recommended** | Lopsided or ragged outline (tags: `high-asymmetry`, `irregular-border`) | Retake the photo in good light; if the skin spot persists or changes, see a doctor / dermatologist; for posture, adjust the setup or consult a physiotherapist |
| **Needs Re-capture** | No clear subject, or the subject fills the frame | Retake: centre the subject, plain background, even lighting, camera level (use the rotation option if the photo is tilted) |

The session summary counts clear / re-check / re-capture captures, lists the tags seen, and exports
`session_log.json` and `session_log.csv` so a person (or clinic) can follow the trend over time.

---

## Course concepts → code

| Concept from the labs | Where |
| :-- | :-- |
| `imread`, shape / channels / dtype | `preprocessing.load_and_inspect` |
| `getRotationMatrix2D`, `warpAffine` | `preprocessing.rotate_image` |
| `cvtColor`, `GaussianBlur` | `preprocessing.to_grayscale_and_blur` |
| `threshold` (binary) | `segmentation_edges.apply_thresholding` |
| `Sobel`, `magnitude`, `convertScaleAbs` | `segmentation_edges.sobel_edges` |
| Prewitt kernels with `filter2D` | `segmentation_edges.prewitt_edges` |
| `Canny` and webcam challenge (`q` to exit) | `segmentation_edges.canny_edges`, `webcam_realtime.run_webcam` |
| List / tuple / set / dict, loops | `analytics_storage.SessionStore` |
| ReLU, Sigmoid, forward / backward propagation, gradient descent | `neural_classifier.py` |
| `matplotlib` | `visualizer.py` |

---

## Team workflow (4 members)

| Member | Branch | Files |
| :-- | :-- | :-- |
| 1 – Preprocessing & Webcam | `feature/preprocessing-webcam` | `src/preprocessing.py`, `src/webcam_realtime.py` |
| 2 – Thresholding & Edges | `feature/segmentation-edges` | `src/segmentation_edges.py` |
| 3 – Neural scoring & Data structures | `feature/neural-data-core` | `src/neural_classifier.py`, `src/analytics_storage.py` |
| 4 – Integration, Viz & Docs | `feature/integration-viz-docs` | `main.py`, `src/visualizer.py`, `README.md`, `requirements.txt` |

Never push directly to `main`; open a Pull Request and have at least one teammate review it. Commit prefixes:
`feat:`, `fix:`, `docs:`, `chore:`. Sync with `git pull origin main` + `git merge main` before pushing.

## License

GNU GPL v3 — see [LICENSE](LICENSE).
