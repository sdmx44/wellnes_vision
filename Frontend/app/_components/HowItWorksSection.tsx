"use client";

import { useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  Binary,
  BrainCircuit,
  Filter,
  GitBranch,
  ScanLine,
  Sparkles,
  Upload,
  Waves,
} from "lucide-react";

const STEPS = [
  {
    id: "01",
    title: "Upload & orient",
    summary: "Pick a JPG, PNG or BMP and correct camera tilt.",
    description:
      "The dashboard sends the file as multipart/form-data to the FastAPI upload endpoint. Rotation is optional but useful when the camera was tilted; the service accepts −360° to +360°.",
    icon: Upload,
    outputs: ["Original image", "Applied rotation", "Filename & dimensions"],
    code: `POST /api/v1/analysis/image/upload
file=@capture.png
rotate=0
canny_preset=medium`,
  },
  {
    id: "02",
    title: "Normalize & blur",
    summary: "Grayscale conversion followed by a Gaussian blur.",
    description:
      "Colour information is dropped so the analysis focuses on structure. A Gaussian kernel then smooths sensor noise and texture before any threshold is applied.",
    icon: Waves,
    outputs: ["Grayscale stage", "Blurred stage", "Noise-reduced silhouette"],
    code: `gray  = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
blur  = cv2.GaussianBlur(gray, (5, 5), 0)`,
  },
  {
    id: "03",
    title: "Segment the subject",
    summary: "Otsu thresholding isolates the foreground.",
    description:
      "Otsu's method chooses a threshold from the image histogram, then the pipeline checks whether the mask is inverted and normalises it. The foreground share becomes the first metric.",
    icon: Binary,
    outputs: ["Binary mask", "Threshold used", "Foreground ratio"],
    code: `threshold, mask = cv2.threshold(
  blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU
)
# inverted masks are detected and flipped`,
  },
  {
    id: "04",
    title: "Trace the boundary",
    summary: "Sobel, Prewitt and Canny edge maps.",
    description:
      "Sobel and Prewitt compute horizontal and vertical gradients; Canny adds non-maximum suppression and hysteresis to produce thin, connected edges. The low/medium/high presets change the Canny threshold pair.",
    icon: GitBranch,
    outputs: ["Sobel stage", "Prewitt stage", "Canny stage", "Edge density"],
    code: `low, high = { low: (50,150), medium: (100,200), high: (150,250) }
sobel   = cv2.Sobel(blur, cv2.CV_64F, 1, 0, ksize=3)
prewitt = cv2.filter2D(blur, -1, prewitt_kernel)
canny   = cv2.Canny(blur, low, high)`,
  },
  {
    id: "05",
    title: "Measure four features",
    summary: "Framing, edge density, symmetry and border shape.",
    description:
      "The pipeline reduces the stages to four normalised numbers. The left/right mirror comparison captures asymmetry, while outline length against the convex hull captures border irregularity.",
    icon: Filter,
    outputs: [
      "foreground_ratio",
      "edge_density",
      "asymmetry",
      "border_irregularity",
    ],
    code: `metrics = {
  foreground_ratio: 0.0938,
  edge_density: 0.0050,
  asymmetry: 0.0686,
  border_irregularity: 0.2525,
}`,
  },
  {
    id: "06",
    title: "Classify & report",
    summary: "A 4 → 8 → 1 network returns the status.",
    description:
      "The four metrics feed a from-scratch NumPy network with eight ReLU hidden units and a sigmoid output. A framing quality gate can override the network with Needs Re-capture when no clear subject is present.",
    icon: BrainCircuit,
    outputs: ["Label & label name", "Probability", "Tags", "Disclaimer"],
    code: `label      : 1
label_name : High Asymmetry / Re-check Recommended
probability: 0.9990
recapture  : false`,
  },
] as const;

export default function HowItWorksSection() {
  const [activeStep, setActiveStep] = useState(0);
  const step = STEPS[activeStep];
  const ActiveIcon = step.icon;

  return (
    <section
      id="how-it-works"
      className="relative w-full overflow-hidden border-t border-border bg-background py-20 sm:py-24"
    >
      {/* Background Grid */}
      <div className="pointer-events-none absolute inset-0 bg-grid-pattern opacity-30" />

      <div className="relative z-10 mx-auto w-full max-w-7xl px-4 sm:px-6 lg:px-8">
        {/* Section Header */}
        <div className="mb-10 flex flex-col justify-between gap-6 md:flex-row md:items-end">
          <div>
            <div className="mb-3 inline-flex items-center gap-2 border border-border bg-muted/30 px-3 py-1.5">
              <Sparkles className="h-3.5 w-3.5 text-muted-foreground" />
              <span className="font-mono text-[10px] font-medium uppercase tracking-[0.12em] text-muted-foreground">
                How It Works
              </span>
            </div>

            <h2 className="text-2xl font-bold tracking-tight text-foreground sm:text-3xl">
              Six stages, one transparent pipeline
            </h2>

            <p className="mt-2 max-w-2xl text-sm leading-6 text-muted-foreground">
              Follow an image from upload to classification. Select a stage to
              see what the service computes and what it returns.
            </p>
          </div>

          <Link
            href="/dashboard"
            className="group inline-flex shrink-0 items-center gap-2 text-sm font-medium text-foreground transition-colors hover:text-muted-foreground"
          >
            <span>Try it on your own image</span>
            <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
          </Link>
        </div>

        {/* Pipeline Strip */}
        <div className="mb-8 flex items-center gap-2 overflow-x-auto border border-border bg-background p-2">
          {STEPS.map((item, index) => {
            const Icon = item.icon;

            return (
              <button
                key={item.id}
                type="button"
                onClick={() => setActiveStep(index)}
                aria-pressed={activeStep === index}
                className={`flex shrink-0 items-center gap-2 px-3 py-2 text-[11px] font-medium transition-colors ${
                  activeStep === index
                    ? "bg-foreground text-background"
                    : "text-muted-foreground hover:bg-muted hover:text-foreground"
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
                <span className="font-mono">{item.id}</span>
                <span>{item.title}</span>
              </button>
            );
          })}
        </div>

        {/* Step Explorer */}
        <div className="grid grid-cols-1 border-l border-t border-border lg:grid-cols-[0.9fr_1.1fr]">
          {/* Step List */}
          <div className="flex flex-col border-b border-r border-border">
            {STEPS.map((item, index) => {
              const Icon = item.icon;
              const isActive = activeStep === index;

              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setActiveStep(index)}
                  aria-pressed={isActive}
                  className={`group flex flex-1 items-start gap-4 border-b border-border p-5 text-left transition-colors last:border-b-0 sm:p-6 ${
                    isActive
                      ? "bg-muted/40"
                      : "bg-background hover:bg-muted/20"
                  }`}
                >
                  <div
                    className={`flex h-10 w-10 shrink-0 items-center justify-center border transition-colors ${
                      isActive
                        ? "border-primary/50 bg-background text-primary"
                        : "border-border bg-muted/30 text-muted-foreground group-hover:text-foreground"
                    }`}
                  >
                    <Icon className="h-4 w-4" />
                  </div>

                  <div className="min-w-0 flex-1">
                    <div className="flex items-center justify-between gap-3">
                      <h3
                        className={`text-sm font-semibold transition-colors ${
                          isActive ? "text-foreground" : "text-foreground/90"
                        }`}
                      >
                        {item.title}
                      </h3>

                      <span className="font-mono text-[10px] text-muted-foreground">
                        {item.id}
                      </span>
                    </div>

                    <p className="mt-1 text-xs leading-5 text-muted-foreground">
                      {item.summary}
                    </p>
                  </div>
                </button>
              );
            })}
          </div>

          {/* Step Detail */}
          <div
            className="flex flex-col justify-between border-b border-r border-border bg-background p-5 sm:p-7"
            aria-live="polite"
          >
            <div>
              <div className="flex items-center justify-between gap-4">
                <div className="flex h-10 w-10 items-center justify-center border border-border bg-muted/40 text-primary">
                  <ActiveIcon className="h-[18px] w-[18px]" />
                </div>

                <span className="border border-border bg-muted/30 px-2.5 py-1 font-mono text-[10px] uppercase tracking-wider text-muted-foreground">
                  Stage {step.id} / 06
                </span>
              </div>

              <h3 className="mt-6 text-xl font-semibold tracking-tight text-foreground sm:text-2xl">
                {step.title}
              </h3>

              <p className="mt-3 text-sm leading-7 text-muted-foreground">
                {step.description}
              </p>

              <div className="mt-6">
                <span className="font-mono text-[10px] font-medium uppercase tracking-wider text-muted-foreground">
                  Reported outputs
                </span>

                <div className="mt-3 flex flex-wrap gap-2">
                  {step.outputs.map((output) => (
                    <span
                      key={output}
                      className="border border-border bg-muted/30 px-2.5 py-1 font-mono text-[10px] text-muted-foreground"
                    >
                      {output}
                    </span>
                  ))}
                </div>
              </div>
            </div>

            {/* Code Block */}
            <div className="mt-8 overflow-hidden border border-border bg-[#111111] font-mono text-xs">
              <div className="flex items-center justify-between border-b border-white/10 px-4 py-3">
                <div className="flex items-center gap-2 text-[#a1a1aa]">
                  <ScanLine className="h-3.5 w-3.5" />
                  <span className="text-[11px]">pipeline / stage-{step.id}</span>
                </div>

                <span className="text-[10px] uppercase tracking-wider text-[#71717a]">
                  opencv
                </span>
              </div>

              <pre className="overflow-x-auto p-4 text-[11px] leading-6 text-[#d4d4d8]">
                <code>{step.code}</code>
              </pre>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
