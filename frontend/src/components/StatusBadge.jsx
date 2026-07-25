import { STATUS_COLORS } from "../constants/theme";

const STATUS_LABELS = {
  queued: "Queued",
  running: "Running",
  complete: "Complete",
  failed: "Failed",
};

export function StatusBadge({ status, pulse = false }) {
  const isRunning = status === "running" || status === "queued";
  return (
    <span
      className={`inline-flex items-center gap-1.5 text-xs px-2.5 py-1 rounded-full font-semibold capitalize ${
        STATUS_COLORS[status] || "text-gray-400 bg-gray-400/10"
      }`}
    >
      {pulse && isRunning && (
        <span className="w-1.5 h-1.5 rounded-full bg-current animate-pulse" />
      )}
      {STATUS_LABELS[status] || status}
    </span>
  );
}
