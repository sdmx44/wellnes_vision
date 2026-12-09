import Link from "next/link";
import {
  ArrowRight,
  CheckCircle,
  CircleDot,
  Info,
  Layers,
  PersonStanding,
  ScanFace,
} from "lucide-react";

const ANALYSIS_TYPES = [
  {
    id: "skin",
    title: "Skin Spot Analysis",
    subtitle: "Shape, symmetry & border",
    icon: CircleDot,
    description:
      "Upload a close, well-lit photo of a skin spot. WellnessVision segments the spot and measures how symmetric its shape is and how irregular its boundary appears.",
    measures: [
      "Spot shape and left/right symmetry",
      "Border irregularity against the convex hull",
      "Edge density around the boundary",
      "Foreground framing ratio",
    ],
    tip: "Fill roughly 10–70% of the frame with the spot and keep the camera parallel to the skin.",
    dashboardLabel: "Analyze a skin spot",
    tag: "#skin-spot",
  },
  {
    id: "posture",
    title: "Posture Analysis",
    subtitle: "Shoulders, head & alignment",
    icon: PersonStanding,
    description:
      "Upload a straight-on upper-body photo. The same pipeline segments your silhouette and uses mirror asymmetry to estimate shoulder alignment and head positioning.",
    measures: [
      "Upper-body posture and shoulder alignment",
      "Head positioning approximated by mirror symmetry",
      "Silhouette border regularity",
      "Foreground framing ratio",
    ],
    tip: "Stand centred, face the camera, and keep both shoulders inside the frame.",
    dashboardLabel: "Analyze posture",
    tag: "#posture",
  },
] as const;

export default function AnalysisTypesSection() {
  return (
    <section
      id="analysis"
      className="relative w-full overflow-hidden border-t border-border bg-background py-20 sm:py-24"
    >
      {/* Background Grid */}
      <div className="pointer-events-none absolute inset-0 bg-grid-pattern opacity-30" />

      <div className="relative z-10 mx-auto w-full max-w-7xl px-4 sm:px-6 lg:px-8">
        {/* Section Header */}
        <div className="mx-auto max-w-3xl space-y-4 text-center">
          <div className="inline-flex items-center gap-2 border border-border bg-muted/30 px-3 py-1.5">
            <Layers className="h-3.5 w-3.5 text-muted-foreground" />
            <span className="font-mono text-[10px] font-medium uppercase tracking-[0.12em] text-muted-foreground">
              Analysis Types
            </span>
          </div>

          <h2 className="text-2xl font-bold tracking-tight text-foreground sm:text-3xl lg:text-4xl">
            Two focused visual checks
          </h2>

          <p className="mx-auto max-w-2xl text-sm leading-6 text-muted-foreground sm:text-base">
            Choose the kind of capture you want to inspect. Both modes surface
            the same four OpenCV metrics, interpreted with guidance tailored to
            your subject.
          </p>
        </div>

        {/* Analysis Cards */}
        <div className="mt-12 grid grid-cols-1 border-l border-t border-border md:grid-cols-2">
          {ANALYSIS_TYPES.map((type) => {
            const Icon = type.icon;

            return (
              <article
                key={type.id}
                className="group flex flex-col justify-between border-b border-r border-border bg-background p-6 transition-colors duration-200 hover:bg-muted/30 sm:p-8"
              >
                <div>
                  {/* Card Header */}
                  <div className="mb-6 flex items-center justify-between gap-4">
                    <div className="flex h-12 w-12 items-center justify-center border border-border bg-muted/30 text-foreground transition-colors group-hover:border-primary/40 group-hover:text-primary">
                      <Icon className="h-5 w-5" />
                    </div>

                    <span className="border border-border px-2.5 py-1 font-mono text-[10px] text-muted-foreground">
                      {type.tag}
                    </span>
                  </div>

                  <p className="font-mono text-[10px] font-medium uppercase tracking-[0.14em] text-muted-foreground">
                    {type.subtitle}
                  </p>

                  <h3 className="mt-2 text-xl font-semibold tracking-tight text-foreground sm:text-2xl">
                    {type.title}
                  </h3>

                  <p className="mt-3 text-sm leading-7 text-muted-foreground">
                    {type.description}
                  </p>

                  {/* Measures */}
                  <div className="mt-7 border-t border-border pt-5">
                    <span className="font-mono text-[10px] font-medium uppercase tracking-wider text-muted-foreground">
                      What is measured
                    </span>

                    <ul className="mt-4 space-y-3">
                      {type.measures.map((measure) => (
                        <li
                          key={measure}
                          className="flex items-start gap-2.5 text-xs leading-5 text-muted-foreground"
                        >
                          <CheckCircle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-600 dark:text-emerald-400" />
                          <span>{measure}</span>
                        </li>
                      ))}
                    </ul>
                  </div>

                  {/* Capture Tip */}
                  <div className="mt-6 flex items-start gap-2.5 border border-border bg-muted/30 p-3">
                    <ScanFace className="mt-0.5 h-4 w-4 shrink-0 text-muted-foreground" />

                    <span className="text-xs leading-5 text-muted-foreground">
                      <span className="font-medium text-foreground">
                        Capture tip:
                      </span>{" "}
                      {type.tip}
                    </span>
                  </div>
                </div>

                {/* Card Footer */}
                <Link
                  href="/dashboard"
                  className="group/link mt-7 flex items-center justify-between border-t border-border pt-5 text-sm font-semibold text-foreground transition-colors hover:text-muted-foreground"
                >
                  <span>{type.dashboardLabel}</span>

                  <ArrowRight className="h-4 w-4 transition-transform group-hover/link:translate-x-1" />
                </Link>
              </article>
            );
          })}
        </div>

        {/* Shared Pipeline Note */}
        <div className="mx-auto mt-8 flex max-w-3xl items-start justify-center gap-2.5 border border-border bg-muted/20 px-4 py-3 text-center text-xs leading-5 text-muted-foreground">
          <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" />
          <span>
            Both modes call the same FastAPI analysis endpoint. The selected
            type adjusts dashboard guidance only — no separate model or
            diagnosis is implied.
          </span>
        </div>
      </div>
    </section>
  );
}
