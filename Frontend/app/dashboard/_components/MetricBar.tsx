type MetricBarProps = {
  label: string;
  value: number;
  description: string;
};

export default function MetricBar({
  label,
  value,
  description,
}: MetricBarProps) {
  const safeValue = Number.isFinite(value) ? Math.min(1, Math.max(0, value)) : 0;
  const percentage = safeValue * 100;

  return (
    <div className="border border-border bg-background p-4">
      <div className="flex items-baseline justify-between gap-2">
        <span className="text-xs font-medium text-foreground">{label}</span>

        <span className="font-mono text-[11px] text-muted-foreground">
          {percentage.toFixed(1)}%
        </span>
      </div>

      <div className="mt-2.5 h-1.5 w-full overflow-hidden bg-muted">
        <div
          className="h-full bg-foreground/80 transition-[width] duration-500 ease-out"
          style={{ width: `${percentage}%` }}
        />
      </div>

      <p className="mt-2 text-[10px] leading-4 text-muted-foreground">
        {description}
      </p>
    </div>
  );
}
