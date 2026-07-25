import { formatPercent } from "../../utils/format";

export function AccuracyBar({ cleanAcc, advAcc }) {
  const cleanPct = cleanAcc * 100;
  const advPct = advAcc * 100;
  const drop = cleanPct - advPct;

  return (
    <div className="space-y-2">
      <div className="flex justify-between text-xs">
        <span className="text-gray-500">Accuracy under attack</span>
        <span className="text-orange-400 font-medium">−{drop.toFixed(0)} pts</span>
      </div>
      <div className="relative h-8 bg-surface-overlay rounded-lg overflow-hidden border border-surface-border">
        <div
          className="absolute inset-y-0 left-0 bg-gradient-to-r from-emerald-600/50 to-emerald-500/30 rounded-l-lg transition-all duration-700"
          style={{ width: `${cleanPct}%` }}
        />
        <div
          className="absolute inset-y-0 left-0 bg-gradient-to-r from-orange-600/70 to-red-500/50 rounded-l-lg transition-all duration-700"
          style={{ width: `${advPct}%` }}
        />
        <span className="absolute inset-0 flex items-center justify-center text-xs font-semibold text-white drop-shadow-sm">
          {formatPercent(cleanAcc, 0)} → {formatPercent(advAcc, 0)}
        </span>
      </div>
    </div>
  );
}
