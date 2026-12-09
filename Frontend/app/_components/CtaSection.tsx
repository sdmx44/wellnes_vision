import Link from "next/link";
import { ArrowRight, ScanLine, ShieldCheck, Sparkles } from "lucide-react";

import { apiLinks } from "../../api/wellnessvision";

export default function CtaSection() {
  return (
    <section
      id="get-started"
      className="relative w-full overflow-hidden border-b border-border bg-background py-20 sm:py-24"
    >
      {/* Background Grid */}
      <div className="pointer-events-none absolute inset-0 bg-grid-pattern opacity-30" />

      <div className="relative z-10 mx-auto w-full max-w-5xl px-4 sm:px-6 lg:px-8">
        <div className="border border-border bg-background">
          {/* Main Content */}
          <div className="px-6 py-12 text-center sm:px-12 sm:py-16">
            {/* Eyebrow */}
            <div className="mb-7 inline-flex items-center gap-2 border border-border bg-muted/30 px-3 py-1.5">
              <Sparkles className="h-3.5 w-3.5 text-muted-foreground" />
              <span className="font-mono text-[10px] font-medium uppercase tracking-[0.12em] text-muted-foreground">
                No account. No setup. Just an image.
              </span>
            </div>

            {/* Heading */}
            <h2 className="mx-auto max-w-3xl text-3xl font-bold leading-tight tracking-tight text-foreground sm:text-5xl">
              Ready to analyze a capture?
              <br className="hidden sm:block" /> Open the dashboard and see the
              pipeline work.
            </h2>

            {/* Description */}
            <p className="mx-auto mt-5 max-w-2xl text-sm leading-7 text-muted-foreground sm:text-base">
              Upload a JPG, PNG or BMP, choose an analysis type, correct the
              rotation if needed, and pick a Canny preset. WellnessVision
              returns metrics, processing details and a Clear, Re-check or
              Re-capture status.
            </p>

            {/* Actions */}
            <div className="mt-10 flex flex-col items-center justify-center gap-3 sm:flex-row">
              <Link
                href="/dashboard"
                className="group inline-flex h-12 w-full items-center justify-center gap-2 rounded-sm bg-foreground px-7 text-sm font-semibold text-background transition-colors hover:opacity-90 active:opacity-80 sm:w-auto"
              >
                <span>Open Analysis Dashboard</span>
                <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
              </Link>

              <a
                href={apiLinks.docs}
                target="_blank"
                rel="noopener noreferrer"
                className="group inline-flex h-12 w-full items-center justify-center gap-2 rounded-sm border border-border bg-background px-7 text-sm font-medium text-foreground transition-colors hover:bg-muted sm:w-auto"
              >
                <ScanLine className="h-4 w-4 text-muted-foreground transition-colors group-hover:text-foreground" />
                <span>FastAPI Documentation</span>
              </a>
            </div>
          </div>

          {/* Trust Indicators */}
          <div className="grid grid-cols-1 border-t border-border sm:grid-cols-3">
            <div className="flex min-h-16 items-center justify-center gap-2 border-b border-border px-4 py-4 text-xs text-muted-foreground sm:border-b-0 sm:border-r">
              <ShieldCheck className="h-4 w-4 shrink-0" />
              <span>No sign-up or user accounts</span>
            </div>

            <div className="flex min-h-16 items-center justify-center gap-2 border-b border-border px-4 py-4 text-xs text-muted-foreground sm:border-b-0 sm:border-r">
              <ShieldCheck className="h-4 w-4 shrink-0" />
              <span>JPG, PNG and BMP supported</span>
            </div>

            <div className="flex min-h-16 items-center justify-center gap-2 px-4 py-4 text-xs text-muted-foreground">
              <ShieldCheck className="h-4 w-4 shrink-0" />
              <span>Educational demo — not a diagnosis</span>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
