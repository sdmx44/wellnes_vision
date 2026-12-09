"use client";

import {
  Activity,
  AlertTriangle,
  Download,
  FileImage,
  FileJson,
  Loader2,
  RefreshCw,
  Trash2,
} from "lucide-react";

import {
  getSessionExportUrl,
  type AnalysisRecord,
  type SessionSummary,
} from "@/api/wellnessvision";
import StatusBadge from "./StatusBadge";
import { formatPercent, formatTimestamp } from "../_lib/format";

type SessionAnalyticsProps = {
  summary: SessionSummary | null;
  records: AnalysisRecord[];
  isLoading: boolean;
  error: string | null;
  isResetting: boolean;
  onRefresh: () => void;
  onReset: () => void;
};

export default function SessionAnalytics({
  summary,
  records,
  isLoading,
  error,
  isResetting,
  onRefresh,
  onReset,
}: SessionAnalyticsProps) {
  const total = summary?.total ?? 0;

  const stats = summary
    ? [
        { label: "Total captures", value: String(summary.total) },
        { label: "Clear", value: String(summary.clear) },
        { label: "Re-check", value: String(summary.flagged) },
        { label: "Re-capture", value: String(summary.recapture) },
        {
          label: "Mean re-check probability",
          value: formatPercent(summary.mean_probability),
        },
        { label: "Unique images", value: String(summary.unique_images) },
      ]
    : [];

  const distribution =
    summary && total > 0
      ? [
          {
            label: "Clear",
            count: summary.clear,
            className: "bg-emerald-500",
          },
          {
            label: "Re-check",
            count: summary.flagged,
            className: "bg-amber-500",
          },
          {
            label: "Re-capture",
            count: summary.recapture,
            className: "bg-rose-500",
          },
        ]
      : [];

  return (
    <section aria-labelledby="analytics-heading" className="mt-10">
      {/* Header */}
      <div className="mb-6 flex flex-col justify-between gap-4 lg:flex-row lg:items-end">
        <div>
          <div className="mb-3 inline-flex items-center gap-2 border border-border bg-muted/30 px-3 py-1.5">
            <Activity className="h-3.5 w-3.5 text-muted-foreground" />
            <span className="font-mono text-[10px] font-medium uppercase tracking-[0.12em] text-muted-foreground">
              Session Analytics
            </span>
          </div>

          <h2
            id="analytics-heading"
            className="text-2xl font-bold tracking-tight text-foreground sm:text-3xl"
          >
            History from the FastAPI session
          </h2>

          <p className="mt-2 max-w-2xl text-sm leading-6 text-muted-foreground">
            Every successful analysis is appended to the backend session store.
            Summaries and recent captures refresh after each run.
          </p>
        </div>

        {/* Actions */}
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={onRefresh}
            disabled={isLoading}
            className="inline-flex h-9 items-center gap-2 border border-border bg-background px-3 text-[10px] font-semibold uppercase tracking-wider text-foreground transition-colors hover:bg-muted disabled:cursor-not-allowed disabled:opacity-50"
          >
            {isLoading ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <RefreshCw className="h-3.5 w-3.5" />
            )}
            Refresh
          </button>

          <a
            href={getSessionExportUrl("csv")}
            className="inline-flex h-9 items-center gap-2 border border-border bg-background px-3 text-[10px] font-semibold uppercase tracking-wider text-foreground transition-colors hover:bg-muted"
          >
            <Download className="h-3.5 w-3.5" />
            CSV
          </a>

          <a
            href={getSessionExportUrl("json")}
            className="inline-flex h-9 items-center gap-2 border border-border bg-background px-3 text-[10px] font-semibold uppercase tracking-wider text-foreground transition-colors hover:bg-muted"
          >
            <FileJson className="h-3.5 w-3.5" />
            JSON
          </a>

          <button
            type="button"
            onClick={onReset}
            disabled={isResetting || total === 0}
            className="inline-flex h-9 items-center gap-2 border border-destructive/30 bg-background px-3 text-[10px] font-semibold uppercase tracking-wider text-destructive transition-colors hover:bg-destructive/5 disabled:cursor-not-allowed disabled:opacity-40"
          >
            {isResetting ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <Trash2 className="h-3.5 w-3.5" />
            )}
            New session
          </button>
        </div>
      </div>

      {/* Error */}
      {error && (
        <div
          role="alert"
          className="mb-4 flex items-start gap-2.5 border border-destructive/30 bg-destructive/5 px-4 py-3 text-xs leading-5 text-destructive"
        >
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
          <div>
            <p className="font-semibold">Session history unavailable</p>
            <p className="mt-0.5">{error}</p>
          </div>
        </div>
      )}

      {/* Summary Stats */}
      {isLoading && !summary ? (
        <div className="grid grid-cols-2 border-l border-t border-border sm:grid-cols-3 lg:grid-cols-6">
          {Array.from({ length: 6 }).map((_, index) => (
            <div
              key={index}
              className="border-b border-r border-border bg-background p-4"
            >
              <div className="h-2 w-16 animate-pulse bg-muted" />
              <div className="mt-3 h-5 w-10 animate-pulse bg-muted" />
            </div>
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-2 border-l border-t border-border sm:grid-cols-3 lg:grid-cols-6">
          {stats.length > 0 ? (
            stats.map((stat) => (
              <div
                key={stat.label}
                className="border-b border-r border-border bg-background p-4"
              >
                <p className="font-mono text-[10px] uppercase tracking-wider text-muted-foreground">
                  {stat.label}
                </p>

                <p className="mt-2 font-mono text-xl font-semibold tracking-tight text-foreground">
                  {stat.value}
                </p>
              </div>
            ))
          ) : (
            <div className="col-span-full border-b border-r border-border bg-background p-6 text-center text-xs text-muted-foreground">
              No session summary is available yet.
            </div>
          )}
        </div>
      )}

      {/* Status Distribution */}
      {summary && total > 0 && (
        <div className="border-x border-b border-border bg-background p-4 sm:p-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <span className="text-xs font-medium text-foreground">
              Status distribution
            </span>

            <span className="font-mono text-[10px] text-muted-foreground">
              {summary.batches} batches · {summary.unique_images} unique images
            </span>
          </div>

          <div className="mt-3 flex h-2 w-full overflow-hidden bg-muted">
            {distribution.map((segment) => (
              <div
                key={segment.label}
                className={segment.className}
                style={{ width: `${(segment.count / total) * 100}%` }}
                aria-hidden="true"
              />
            ))}
          </div>

          <div className="mt-3 flex flex-wrap items-center gap-x-5 gap-y-2">
            {distribution.map((segment) => (
              <span
                key={segment.label}
                className="flex items-center gap-1.5 font-mono text-[10px] text-muted-foreground"
              >
                <span
                  className={`h-2 w-2 ${segment.className}`}
                  aria-hidden="true"
                />
                {segment.label} ({segment.count})
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Recent Captures */}
      <div className="mt-5 border border-border bg-background">
        <div className="flex items-center justify-between gap-3 border-b border-border px-4 py-3 sm:px-5">
          <h3 className="text-sm font-semibold text-foreground">
            Recent captures
          </h3>

          <span className="font-mono text-[10px] text-muted-foreground">
            {records.length} shown
          </span>
        </div>

        {isLoading && records.length === 0 ? (
          <div className="divide-y divide-border">
            {Array.from({ length: 3 }).map((_, index) => (
              <div key={index} className="flex items-center gap-3 p-4">
                <div className="h-9 w-9 animate-pulse bg-muted" />
                <div className="flex-1">
                  <div className="h-2 w-40 animate-pulse bg-muted" />
                  <div className="mt-2 h-2 w-24 animate-pulse bg-muted" />
                </div>
              </div>
            ))}
          </div>
        ) : records.length === 0 ? (
          <div className="px-6 py-12 text-center">
            <FileImage className="mx-auto h-6 w-6 text-muted-foreground" />

            <p className="mt-3 text-sm font-medium text-foreground">
              No captures in this session yet
            </p>

            <p className="mt-1 text-xs text-muted-foreground">
              Run an analysis above and it will appear here.
            </p>
          </div>
        ) : (
          <div className="divide-y divide-border">
            {[...records].reverse().map((record) => (
              <article
                key={record.id}
                className="flex flex-col gap-3 p-4 transition-colors hover:bg-muted/20 sm:flex-row sm:items-center sm:justify-between sm:px-5"
              >
                <div className="flex min-w-0 items-start gap-3">
                  <div className="flex h-9 w-9 shrink-0 items-center justify-center border border-border bg-muted/30">
                    <FileImage className="h-4 w-4 text-muted-foreground" />
                  </div>

                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium text-foreground">
                      {record.image}
                    </p>

                    <p className="mt-0.5 font-mono text-[10px] text-muted-foreground">
                      #{record.id} · {formatTimestamp(record.timestamp)}
                    </p>

                    <div className="mt-1.5 flex flex-wrap gap-x-3 gap-y-1 font-mono text-[10px] text-muted-foreground">
                      <span>asym {formatPercent(record.metrics.asymmetry)}</span>
                      <span>
                        border{" "}
                        {formatPercent(record.metrics.border_irregularity)}
                      </span>
                      <span>
                        fg {formatPercent(record.metrics.foreground_ratio)}
                      </span>
                      <span>
                        edge {formatPercent(record.metrics.edge_density)}
                      </span>
                    </div>
                  </div>
                </div>

                <div className="flex shrink-0 flex-wrap items-center gap-3 sm:justify-end">
                  <span className="font-mono text-[10px] text-muted-foreground">
                    {formatPercent(record.result.probability)}
                  </span>

                  <StatusBadge result={record.result} />
                </div>
              </article>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}
