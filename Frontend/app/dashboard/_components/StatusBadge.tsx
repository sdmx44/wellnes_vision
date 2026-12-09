import {
  AlertTriangle,
  CheckCircle2,
  RefreshCw,
  type LucideIcon,
} from "lucide-react";

import type { ClassificationResult } from "@/api/wellnessvision";

export type OutcomeId = "clear" | "recheck" | "recapture";

export interface Outcome {
  id: OutcomeId;
  label: string;
  description: string;
  icon: LucideIcon;
  iconClass: string;
  badgeClass: string;
  barClass: string;
  panelClass: string;
}

const OUTCOMES: Record<OutcomeId, Outcome> = {
  clear: {
    id: "clear",
    label: "Clear",
    description:
      "Framing and symmetry look consistent in this first-pass check.",
    icon: CheckCircle2,
    iconClass: "text-emerald-600 dark:text-emerald-400",
    badgeClass:
      "border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300",
    barClass: "bg-emerald-500",
    panelClass: "border-emerald-500/30 bg-emerald-500/[0.06]",
  },
  recheck: {
    id: "recheck",
    label: "Re-check Recommended",
    description:
      "Asymmetry, border shape or edge responses pushed the model upward.",
    icon: AlertTriangle,
    iconClass: "text-amber-600 dark:text-amber-400",
    badgeClass:
      "border-amber-500/30 bg-amber-500/10 text-amber-700 dark:text-amber-300",
    barClass: "bg-amber-500",
    panelClass: "border-amber-500/30 bg-amber-500/[0.06]",
  },
  recapture: {
    id: "recapture",
    label: "Needs Re-capture",
    description:
      "The framing quality gate could not find a clear, measurable subject.",
    icon: RefreshCw,
    iconClass: "text-rose-600 dark:text-rose-400",
    badgeClass:
      "border-rose-500/30 bg-rose-500/10 text-rose-700 dark:text-rose-300",
    barClass: "bg-rose-500",
    panelClass: "border-rose-500/30 bg-rose-500/[0.06]",
  },
};

export function getOutcome(result: ClassificationResult): Outcome {
  if (result.recapture) {
    return OUTCOMES.recapture;
  }

  if (result.label === 1) {
    return OUTCOMES.recheck;
  }

  return OUTCOMES.clear;
}

type StatusBadgeProps = {
  result: ClassificationResult;
  className?: string;
};

export default function StatusBadge({
  result,
  className = "",
}: StatusBadgeProps) {
  const outcome = getOutcome(result);
  const Icon = outcome.icon;

  return (
    <span
      className={`inline-flex items-center gap-1.5 border px-2 py-1 font-mono text-[10px] uppercase tracking-wider ${outcome.badgeClass} ${className}`}
    >
      <Icon className="h-3 w-3" aria-hidden="true" />
      {outcome.label}
    </span>
  );
}
