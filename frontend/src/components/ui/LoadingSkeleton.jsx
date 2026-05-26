export function LoadingSkeleton({ lines = 3, className = "" }) {
  return (
    <div className={`space-y-3 animate-pulse ${className}`} aria-hidden>
      {Array.from({ length: lines }).map((_, i) => (
        <div
          key={i}
          className="h-4 rounded-lg bg-surface-border/80"
          style={{ width: `${100 - i * 12}%` }}
        />
      ))}
    </div>
  );
}

export function LoadingCard({ label = "Loading…" }) {
  return (
    <div className="glass-panel rounded-2xl p-6 flex items-center gap-3">
      <div className="w-8 h-8 rounded-full border-2 border-brand border-t-transparent animate-spin" />
      <span className="text-sm text-gray-400">{label}</span>
    </div>
  );
}
