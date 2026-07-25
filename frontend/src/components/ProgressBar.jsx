export function ProgressBar({ progress, status, label }) {
  const pct = status === "complete" ? 100 : Math.min(100, parseInt(progress || "0", 10) || 0);
  const color =
    status === "complete"
      ? "from-emerald-500 to-emerald-400"
      : status === "failed"
      ? "from-red-500 to-red-400"
      : status === "running"
      ? "from-brand to-blue-400"
      : "from-gray-600 to-gray-500";

  return (
    <div className="space-y-1.5">
      {label && (
        <div className="flex justify-between text-xs">
          <span className="text-gray-500 truncate pr-2">{label}</span>
          <span className="text-gray-400 font-mono tabular-nums flex-shrink-0">{pct}%</span>
        </div>
      )}
      <div className="h-2 bg-surface-overlay rounded-full overflow-hidden border border-surface-border/80">
        <div
          className={`h-full rounded-full bg-gradient-to-r ${color} transition-all duration-700 ease-out relative overflow-hidden`}
          style={{ width: `${pct}%` }}
        >
          {status === "running" && pct > 0 && pct < 100 && (
            <div className="absolute inset-0 shimmer-bar opacity-60" />
          )}
        </div>
      </div>
    </div>
  );
}
