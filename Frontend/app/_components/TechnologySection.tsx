import Link from "next/link";
import {
  ArrowRight,
  Boxes,
  BrainCircuit,
  Code2,
  Eye,
  Layers,
  Terminal,
  Users,
  Zap,
} from "lucide-react";

export default function TechnologySection() {
  const technologies = [
    {
      title: "Python",
      icon: Code2,
      role: "Pipeline orchestration",
      detail:
        "Coordinates decoding, preprocessing, feature extraction and classification in one readable workflow.",
      tag: "#python",
    },
    {
      title: "FastAPI",
      icon: Zap,
      role: "Typed REST layer",
      detail:
        "Exposes analysis, model, session and sample endpoints with Pydantic validation and CORS.",
      tag: "#fastapi",
    },
    {
      title: "OpenCV",
      icon: Eye,
      role: "Image processing",
      detail:
        "Handles grayscale conversion, Gaussian blur, Otsu thresholding, Sobel, Prewitt and Canny.",
      tag: "#opencv",
    },
    {
      title: "NumPy",
      icon: Boxes,
      role: "Math & tensors",
      detail:
        "Powers metric normalisation and the from-scratch neural network used for classification.",
      tag: "#numpy",
    },
    {
      title: "Neural Networks",
      icon: BrainCircuit,
      role: "4 → 8 → 1 classifier",
      detail:
        "Eight ReLU hidden units and a sigmoid output turn four metrics into a probability.",
      tag: "#neural-net",
    },
    {
      title: "Next.js",
      icon: Layers,
      role: "Analysis dashboard",
      detail:
        "Delivers the upload flow, result visualisation and live session analytics you see here.",
      tag: "#nextjs",
    },
  ];

  return (
    <section
      id="technology"
      className="relative w-full overflow-hidden border-t border-border bg-background py-20 sm:py-24"
    >
      {/* Background Grid */}
      <div className="pointer-events-none absolute inset-0 bg-grid-pattern opacity-30" />

      <div className="relative z-10 mx-auto w-full max-w-7xl px-4 sm:px-6 lg:px-8">
        {/* Section Header */}
        <div className="mb-10 flex flex-col justify-between gap-5 md:flex-row md:items-end">
          <div>
            <div className="mb-3 inline-flex items-center gap-2 border border-border bg-muted/30 px-3 py-1.5">
              <Terminal className="h-3.5 w-3.5 text-muted-foreground" />
              <span className="font-mono text-[10px] font-medium uppercase tracking-[0.12em] text-muted-foreground">
                Technology Stack
              </span>
            </div>

            <h2 className="text-2xl font-bold tracking-tight text-foreground sm:text-3xl">
              Small, inspectable, and reproducible
            </h2>

            <p className="mt-2 max-w-2xl text-sm leading-6 text-muted-foreground sm:text-base">
              WellnessVision pairs a classic OpenCV pipeline with a compact
              NumPy network and a typed FastAPI service — no black-box vision
              model required.
            </p>
          </div>

          <Link
            href="/dashboard"
            className="group inline-flex shrink-0 items-center gap-2 text-sm font-medium text-foreground transition-colors hover:text-muted-foreground"
          >
            <span>Open the dashboard</span>
            <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
          </Link>
        </div>

        {/* Technology Grid */}
        <div className="grid grid-cols-1 border-l border-t border-border sm:grid-cols-2 lg:grid-cols-3">
          {technologies.map((technology, idx) => {
            const Icon = technology.icon;

            return (
              <article
                key={technology.tag}
                className="group flex min-h-[290px] flex-col justify-between border-b border-r border-border bg-background p-6 transition-colors duration-200 hover:bg-muted/30"
              >
                <div>
                  {/* Header */}
                  <div className="mb-5 flex items-center justify-between">
                    <div className="flex h-10 w-10 items-center justify-center border border-border bg-muted/30 text-foreground transition-colors group-hover:border-foreground/40">
                      <Icon className="h-5 w-5" />
                    </div>

                    <span className="border border-border px-2.5 py-1 font-mono text-[10px] text-muted-foreground">
                      {technology.tag}
                    </span>
                  </div>

                  {/* Title */}
                  <div className="flex items-start justify-between gap-3">
                    <h3 className="text-base font-semibold text-foreground">
                      {technology.title}
                    </h3>

                    <span className="font-mono text-[10px] text-muted-foreground">
                      {String(idx + 1).padStart(2, "0")}
                    </span>
                  </div>

                  {/* Role */}
                  <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-2 text-xs text-muted-foreground">
                    <span className="flex items-center gap-1.5">
                      <Users className="h-3.5 w-3.5" />
                      {technology.role}
                    </span>
                  </div>

                  {/* Detail */}
                  <div className="mt-5 border-t border-border pt-4">
                    <span className="font-mono text-[10px] font-medium uppercase tracking-wider text-muted-foreground">
                      In this project
                    </span>

                    <p className="mt-2 text-sm leading-6 text-foreground/80">
                      {technology.detail}
                    </p>
                  </div>
                </div>

                {/* Footer */}
                <div className="mt-6 flex items-center justify-between border-t border-border pt-4">
                  <span className="text-[11px] text-muted-foreground">
                    Open-source tooling
                  </span>

                  <a
                    href="#how-it-works"
                    className="group/link inline-flex items-center gap-1.5 text-xs font-semibold text-foreground transition-colors hover:text-muted-foreground"
                  >
                    <span>See the stage</span>
                    <ArrowRight className="h-3.5 w-3.5 transition-transform group-hover/link:translate-x-1" />
                  </a>
                </div>
              </article>
            );
          })}
        </div>
      </div>
    </section>
  );
}
