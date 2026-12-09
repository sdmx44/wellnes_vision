import Link from "next/link";
import {
  ArrowRight,
  FileJson,
  HeartPulse,
  ScanLine,
  ShieldCheck,
} from "lucide-react";

import { apiLinks } from "../../api/wellnessvision";

function Footer(): React.JSX.Element {
  return (
    <footer className="w-full border-t border-border bg-background text-foreground">
      <div className="mx-auto w-full max-w-7xl px-4 pt-16 pb-8 sm:px-6 lg:px-8 lg:pt-20">
        {/* Main CTA */}
        <div className="py-8 text-center sm:py-12">
          <div className="mb-5 inline-flex items-center gap-2 border border-border bg-muted/30 px-3 py-1.5">
            <span className="h-1.5 w-1.5 bg-foreground" />
            <span className="font-mono text-[10px] font-medium uppercase tracking-[0.12em] text-muted-foreground">
              Visual Wellness &amp; Posture Analysis
            </span>
          </div>

          <h2 className="text-3xl font-bold tracking-tight sm:text-5xl">
            Analyze. Understand. Re-check.
          </h2>

          <p className="mx-auto mt-4 max-w-md text-sm leading-7 text-muted-foreground sm:text-base">
            Upload a skin-spot or posture photo and get a transparent first-pass
            readout powered by OpenCV and a small neural network.
          </p>

          <Link
            href="/dashboard"
            className="group mt-8 inline-flex h-12 items-center justify-center gap-2 rounded-sm bg-foreground px-7 text-sm font-semibold text-background transition-colors hover:opacity-90"
          >
            Open Analysis Dashboard
            <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
          </Link>
        </div>

        {/* Footer Navigation */}
        <div className="mt-12 border-t border-border pt-8 lg:mt-16">
          <div className="flex flex-col items-center justify-between gap-7 lg:flex-row">
            {/* Copyright */}
            <p className="flex items-center gap-2 text-center text-xs text-muted-foreground">
              <ShieldCheck className="h-3.5 w-3.5 shrink-0" />
              © 2026 Kernel Syndicator.
            </p>

            {/* Links */}
            <nav
              aria-label="Footer navigation"
              className="flex flex-wrap items-center justify-center gap-x-6 gap-y-3"
            >
              <Link
                href="/dashboard"
                className="text-xs text-muted-foreground transition-colors hover:text-foreground"
              >
                Dashboard
              </Link>

              <Link
                href="/#how-it-works"
                className="text-xs text-muted-foreground transition-colors hover:text-foreground"
              >
                How It Works
              </Link>

              <Link
                href="/#analysis"
                className="text-xs text-muted-foreground transition-colors hover:text-foreground"
              >
                Analysis Types
              </Link>

              <Link
                href="/#results"
                className="text-xs text-muted-foreground transition-colors hover:text-foreground"
              >
                Results
              </Link>
            </nav>

            {/* API Links */}
            <ul className="flex items-center gap-3">
              <li>
                <a
                  href={apiLinks.docs}
                  aria-label="FastAPI documentation"
                  title="FastAPI documentation"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex h-9 w-9 items-center justify-center border border-border text-muted-foreground transition-colors hover:border-foreground hover:text-foreground"
                >
                  <ScanLine size={17} />
                </a>
              </li>

              <li>
                <a
                  href={apiLinks.openapi}
                  aria-label="OpenAPI schema"
                  title="OpenAPI schema"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex h-9 w-9 items-center justify-center border border-border text-muted-foreground transition-colors hover:border-foreground hover:text-foreground"
                >
                  <FileJson size={17} />
                </a>
              </li>

              <li>
                <a
                  href={apiLinks.health}
                  aria-label="API health check"
                  title="API health check"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex h-9 w-9 items-center justify-center border border-border text-muted-foreground transition-colors hover:border-foreground hover:text-foreground"
                >
                  <HeartPulse size={17} />
                </a>
              </li>
            </ul>
          </div>
        </div>
      </div>
    </footer>
  );
}

export default Footer;
