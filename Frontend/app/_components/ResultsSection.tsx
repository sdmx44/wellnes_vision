import {
  AlertTriangle,
  CheckCircle2,
  Heart,
  RefreshCw,
  ShieldCheck,
} from "lucide-react";

const OUTCOMES = [
  {
    id: "clear",
    title: "Clear",
    subtitle: "Low asymmetry, consistent framing",
    icon: CheckCircle2,
    iconClass: "text-emerald-600 dark:text-emerald-400",
    description:
      "The network returns label 0 and no re-capture flag. The segmented subject fills a sensible share of the frame, and asymmetry and border irregularity stay in the lower range.",
    triggers: [
      "Neural label is 0",
      "No quality-gate override",
      "Foreground ratio between 0.005 and 0.90",
    ],
    tags: ["clear-framing"],
    note: "Keep monitoring the area over time. A clear result is not a medical clearance.",
  },
  {
    id: "recheck",
    title: "Re-check Recommended",
    subtitle: "Asymmetry or border patterns flagged",
    icon: AlertTriangle,
    iconClass: "text-amber-600 dark:text-amber-400",
    description:
      "The classifier returns label 1 without a framing override. High left/right asymmetry, an irregular border, or a strong edge response can all push the probability upward.",
    triggers: [
      "Neural label is 1",
      "High asymmetry or border irregularity",
      "Model-flagged or high edge density",
    ],
    tags: ["high-asymmetry", "irregular-border", "model-flagged"],
    note: "Consider a second photo with softer lighting and a centred subject. If a concern persists, consult a professional.",
  },
  {
    id: "recapture",
    title: "Needs Re-capture",
    subtitle: "No clear subject was found",
    icon: RefreshCw,
    iconClass: "text-rose-600 dark:text-rose-400",
    description:
      "A framing quality gate takes precedence when the foreground share is extremely small or extremely large. In that case the image cannot be measured reliably, regardless of the network output.",
    triggers: [
      "Foreground ratio below 0.005",
      "Foreground ratio above 0.90",
      "Recapture flag set by the quality gate",
    ],
    tags: ["needs-recapture"],
    note: "Reframe the spot or upper body, add contrast, and retake the photo before interpreting any metrics.",
  },
] as const;

export default function ResultsSection() {
  return (
    <section
      id="results"
      className="relative w-full overflow-hidden border-t border-border bg-background py-20 sm:py-24"
    >
      {/* Background Grid */}
      <div className="pointer-events-none absolute inset-0 bg-grid-pattern opacity-30" />

      <div className="relative z-10 mx-auto w-full max-w-7xl px-4 sm:px-6 lg:px-8">
        {/* Section Header */}
        <div className="mx-auto max-w-2xl space-y-3 text-center">
          <div className="mb-3 inline-flex items-center gap-2 border border-border bg-muted/30 px-3 py-1.5">
            <Heart className="h-3.5 w-3.5 text-muted-foreground" />
            <span className="font-mono text-[10px] font-medium uppercase tracking-[0.12em] text-muted-foreground">
              Result States
            </span>
          </div>

          <h2 className="text-2xl font-bold tracking-tight text-foreground sm:text-3xl">
            Three outcomes, clearly explained
          </h2>

          <p className="text-sm leading-6 text-muted-foreground sm:text-base">
            Every analysis ends in one of three states. The dashboard shows the
            probability, the four metrics, and the tags that led to the result.
          </p>
        </div>

        {/* Outcome Cards */}
        <div className="mt-12 grid grid-cols-1 border-l border-t border-border md:grid-cols-3">
          {OUTCOMES.map((outcome, idx) => {
            const Icon = outcome.icon;

            return (
              <article
                key={outcome.id}
                className="flex flex-col justify-between border-b border-r border-border bg-background p-6 transition-colors duration-200 hover:bg-muted/30 sm:p-7"
              >
                <div>
                  {/* Status */}
                  <div className="mb-5 flex items-center gap-2">
                    <Icon className={`h-4 w-4 ${outcome.iconClass}`} />

                    <span className="font-mono text-[10px] uppercase tracking-wider text-muted-foreground">
                      {outcome.title}
                    </span>
                  </div>

                  {/* Quote-style Marker */}
                  <div className="mb-4 flex items-center justify-between">
                    <div className="flex h-10 w-10 items-center justify-center border border-border bg-muted/40">
                      <Icon className={`h-[18px] w-[18px] ${outcome.iconClass}`} />
                    </div>

                    <span className="font-mono text-[10px] text-muted-foreground">
                      {String(idx + 1).padStart(2, "0")} / 03
                    </span>
                  </div>

                  <h3 className="text-xl font-semibold tracking-tight text-foreground">
                    {outcome.title}
                  </h3>

                  <p className="mt-1 font-mono text-[10px] uppercase tracking-[0.12em] text-muted-foreground">
                    {outcome.subtitle}
                  </p>

                  <p className="mt-4 text-sm leading-7 text-foreground/80">
                    {outcome.description}
                  </p>
                </div>

                {/* Triggers & Tags */}
                <div className="mt-7 border-t border-border pt-5">
                  <div className="mb-5 border border-border bg-muted/30 p-3">
                    <span className="font-mono text-[10px] font-medium uppercase tracking-wider text-muted-foreground">
                      Typical triggers
                    </span>

                    <ul className="mt-2 space-y-1.5">
                      {outcome.triggers.map((trigger) => (
                        <li
                          key={trigger}
                          className="text-xs leading-5 text-muted-foreground"
                        >
                          {trigger}
                        </li>
                      ))}
                    </ul>
                  </div>

                  <div className="flex flex-wrap gap-x-3 gap-y-2">
                    {outcome.tags.map((tag) => (
                      <span
                        key={tag}
                        className="font-mono text-[10px] text-muted-foreground"
                      >
                        #{tag}
                      </span>
                    ))}
                  </div>

                  <p className="mt-4 border-t border-border pt-4 text-xs leading-5 text-muted-foreground">
                    {outcome.note}
                  </p>
                </div>
              </article>
            );
          })}
        </div>

        {/* Disclaimer */}
        <div className="mx-auto mt-8 flex max-w-3xl items-start justify-center gap-2.5 border border-border bg-muted/20 px-4 py-3 text-center text-xs leading-5 text-muted-foreground">
          <ShieldCheck className="mt-0.5 h-3.5 w-3.5 shrink-0" />
          <span>
            WellnessVision is an educational demo, not a medical device. A
            re-check flag is not a diagnosis; consult a professional about any
            health concern.
          </span>
        </div>
      </div>
    </section>
  );
}
