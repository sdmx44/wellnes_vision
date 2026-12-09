import Image from "next/image";
import {
  FileImage,
  Info,
  ScanLine,
  ShieldCheck,
  Tag,
} from "lucide-react";

import type {
  AnalysisResponse,
  AnalysisType,
} from "@/api/wellnessvision";
import MetricBar from "./MetricBar";
import { getOutcome } from "./StatusBadge";
import { formatPercent, formatTimestamp } from "../_lib/format";

const METRIC_DEFINITIONS = [
  {
    key: "asymmetry" as const,
    label: "Asymmetry",
    description: "Left/right mirror mismatch — lower is more symmetric.",
  },
  {
    key: "border_irregularity" as const,
    label: "Border irregularity",
    description: "Outline length against the convex hull.",
  },
  {
    key: "foreground_ratio" as const,
    label: "Foreground ratio",
    description: "Share of the frame occupied by the subject.",
  },
  {
    key: "edge_density" as const,
    label: "Edge density",
    description: "Share of pixels marked as Canny edges.",
  },
];

type ResultsPanelProps = {
  result: AnalysisResponse | null;
  previewUrl: string | null;
  analysisType: AnalysisType;
};

export default function ResultsPanel({
  result,
  previewUrl,
  analysisType,
}: ResultsPanelProps) {
  if (!result) {
    return (
      <section
        aria-labelledby="results-heading"
        className="flex flex-col border border-border bg-background"
      >
        {/* Panel Header */}
        <div className="flex items-center justify-between gap-4 border-b border-border px-5 py-4 sm:px-6">
          <div className="flex items-center gap-2">
            <span className="h-1.5 w-1.5 bg-primary" aria-hidden="true" />
            <h2
              id="results-heading"
              className="text-sm font-semibold text-foreground"
            >
              Analysis result
            </h2>
          </div>

          <span className="font-mono text-[10px] uppercase tracking-wider text-muted-foreground">
            Step 02
          </span>
        </div>

        <div className="flex flex-1 flex-col items-center justify-center px-6 py-16 text-center sm:py-20">
          <div className="flex h-14 w-14 items-center justify-center border border-border bg-muted/30">
            <ScanLine className="h-6 w-6 text-muted-foreground" />
          </div>

          <h3 className="mt-5 text-lg font-semibold text-foreground">
            Your result will appear here
          </h3>

          <p className="mt-2 max-w-sm text-sm leading-6 text-muted-foreground">
            Upload a capture, choose a Canny preset, and run the analysis. The
            status, four metrics and processing details will be shown in this
            panel.
          </p>

          <div className="mt-7 grid w-full max-w-sm grid-cols-2 border-l border-t border-border">
            {[
              ["Status", "Clear / Re-check / Re-capture"],
              ["Metrics", "4 normalised values"],
              ["Processing", "Threshold & Canny pair"],
              ["History", "Saved to the session"],
            ].map(([label, value]) => (
              <div
                key={label}
                className="border-b border-r border-border bg-muted/20 p-3 text-left"
              >
                <p className="font-mono text-[10px] uppercase tracking-wider text-muted-foreground">
                  {label}
                </p>
                <p className="mt-1 text-xs text-foreground">{value}</p>
              </div>
            ))}
          </div>
        </div>
      </section>
    );
  }

  const outcome = getOutcome(result.result);
  const OutcomeIcon = outcome.icon;
  const probability = Math.min(1, Math.max(0, result.result.probability));
  const typeLabel = analysisType === "skin" ? "Skin spot" : "Posture";

  const processingItems: Array<[string, string]> = [
    ["Dimensions", result.dimensions.join(" × ")],
    ["Threshold used", result.processing.threshold_used.toFixed(1)],
    ["Inverted mask", result.processing.inverted ? "Yes" : "No"],
    ["Canny pair", result.processing.canny_pair.join(" / ")],
    ["Threshold pair", result.threshold_pair.join(" / ")],
    ["Record", `#${result.id}`],
    ["Batch", result.batch_id === null ? "—" : `#${result.batch_id}`],
    ["Stage files", String(result.processing.output_files.length)],
  ];

  return (
    <section
      aria-labelledby="results-heading"
      className="flex flex-col border border-border bg-background"
    >
      {/* Panel Header */}
      <div className="flex items-center justify-between gap-4 border-b border-border px-5 py-4 sm:px-6">
        <div className="flex items-center gap-2">
          <span className="h-1.5 w-1.5 bg-primary" aria-hidden="true" />
          <h2
            id="results-heading"
            className="text-sm font-semibold text-foreground"
          >
            Analysis result
          </h2>
        </div>

        <span className="font-mono text-[10px] uppercase tracking-wider text-muted-foreground">
          {typeLabel} · #{result.id}
        </span>
      </div>

      {/* Original Capture */}
      <div className="grid grid-cols-1 border-b border-border sm:grid-cols-[160px_1fr]">
        <div className="relative aspect-square w-full bg-muted/30 sm:aspect-auto sm:min-h-[160px]">
          {previewUrl ? (
            <Image
              src={previewUrl}
              alt={`Analyzed capture ${result.image}`}
              fill
              unoptimized
              sizes="(max-width: 640px) 100vw, 160px"
              className="object-contain"
            />
          ) : (
            <div className="flex h-full min-h-[120px] items-center justify-center">
              <FileImage className="h-6 w-6 text-muted-foreground" />
            </div>
          )}
        </div>

        <div className="flex flex-col justify-center gap-2 border-t border-border p-4 sm:border-l sm:border-t-0">
          <span className="font-mono text-[10px] uppercase tracking-wider text-muted-foreground">
            Original capture
          </span>

          <p className="truncate text-sm font-semibold text-foreground">
            {result.image}
          </p>

          <p className="font-mono text-[10px] leading-5 text-muted-foreground">
            {typeLabel} analysis · {formatTimestamp(result.timestamp)}
          </p>

          <p className="font-mono text-[10px] text-muted-foreground">
            {result.dimensions.join(" × ")} px
          </p>
        </div>
      </div>

      <div className="space-y-6 p-5 sm:p-6">
        {/* Status */}
        <div className={`border p-5 ${outcome.panelClass}`}>
          <div className="flex items-start gap-3">
            <OutcomeIcon
              className={`mt-0.5 h-6 w-6 shrink-0 ${outcome.iconClass}`}
            />

            <div className="min-w-0 flex-1">
              <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-muted-foreground">
                Status
              </p>

              <h3 className="mt-1 text-2xl font-bold tracking-tight text-foreground">
                {outcome.label}
              </h3>

              <p className="mt-1 text-xs leading-5 text-muted-foreground">
                {outcome.description}
              </p>
            </div>

            <span className="shrink-0 border border-border bg-background px-2.5 py-1 font-mono text-[11px] font-semibold text-foreground">
              {formatPercent(probability)}
            </span>
          </div>

          <div className="mt-4">
            <div className="flex items-center justify-between gap-2 font-mono text-[10px] uppercase tracking-wider text-muted-foreground">
              <span>Re-check probability</span>
              <span>label {result.result.label}</span>
            </div>

            <div className="mt-1.5 h-1.5 w-full overflow-hidden bg-foreground/10">
              <div
                className={`h-full transition-[width] duration-500 ease-out ${outcome.barClass}`}
                style={{ width: `${probability * 100}%` }}
              />
            </div>

            <p className="mt-2 font-mono text-[10px] leading-5 text-muted-foreground">
              {result.result.label_name}
            </p>
          </div>
        </div>

        {/* Metrics */}
        <div>
          <div className="mb-3 flex items-center justify-between gap-3">
            <span className="text-xs font-medium text-foreground">
              Extracted metrics
            </span>

            <span className="font-mono text-[10px] text-muted-foreground">
              0 → 1 scale
            </span>
          </div>

          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
            {METRIC_DEFINITIONS.map((metric) => (
              <MetricBar
                key={metric.key}
                label={metric.label}
                value={result.metrics[metric.key]}
                description={metric.description}
              />
            ))}
          </div>
        </div>

        {/* Processing Details */}
        <div>
          <div className="mb-3 flex items-center justify-between gap-3">
            <span className="text-xs font-medium text-foreground">
              Processing details
            </span>

            <span className="font-mono text-[10px] text-muted-foreground">
              OpenCV
            </span>
          </div>

          <dl className="grid grid-cols-2 gap-px border border-border bg-border sm:grid-cols-4">
            {processingItems.map(([term, value]) => (
              <div key={term} className="bg-background p-3">
                <dt className="font-mono text-[10px] uppercase tracking-wider text-muted-foreground">
                  {term}
                </dt>

                <dd className="mt-1 truncate font-mono text-[11px] text-foreground">
                  {value}
                </dd>
              </div>
            ))}
          </dl>
        </div>

        {/* Tags */}
        <div>
          <div className="mb-3 flex items-center gap-2">
            <Tag className="h-3.5 w-3.5 text-muted-foreground" />

            <span className="text-xs font-medium text-foreground">
              Result tags
            </span>
          </div>

          {result.tags.length > 0 ? (
            <div className="flex flex-wrap gap-2">
              {result.tags.map((tag) => (
                <span
                  key={tag}
                  className="border border-border bg-muted/30 px-2.5 py-1 font-mono text-[10px] text-muted-foreground"
                >
                  #{tag}
                </span>
              ))}
            </div>
          ) : (
            <p className="text-xs text-muted-foreground">
              No wellness tags were attached to this capture.
            </p>
          )}
        </div>

        {/* Disclaimer */}
        <div className="flex items-start gap-2.5 border border-border bg-muted/20 px-3 py-3 text-[11px] leading-5 text-muted-foreground">
          <ShieldCheck className="mt-0.5 h-3.5 w-3.5 shrink-0" />
          <span>{result.disclaimer}</span>
        </div>

        <p className="flex items-start gap-2 text-[10px] leading-4 text-muted-foreground">
          <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" />
          A re-check flag is not a diagnosis. This result is an educational
          first-pass signal generated from four image measurements.
        </p>
      </div>
    </section>
  );
}
