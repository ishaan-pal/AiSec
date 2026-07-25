import { VULN_COLORS } from "../../constants/theme";

const VULN_GLOW = {
  LOW: "shadow-green-500/20",
  MEDIUM: "shadow-yellow-500/20",
  HIGH: "shadow-orange-500/20",
  CRITICAL: "shadow-red-500/30",
};

export function VulnBadge({ level, size = "md" }) {
  if (!level) return null;
  const sizeClass =
    size === "lg"
      ? "py-6 px-4"
      : size === "sm"
      ? "py-2 px-3"
      : "py-4 px-4";

  return (
    <div
      className={`rounded-2xl border text-center shadow-lg ${sizeClass} ${
        VULN_COLORS[level] || ""
      } ${VULN_GLOW[level] || ""}`}
    >
      <p className={size === "lg" ? "text-4xl font-black tracking-tight" : "text-2xl font-black"}>
        {level}
      </p>
      <p className="text-xs opacity-75 mt-1 uppercase tracking-wider font-medium">
        Vulnerability
      </p>
    </div>
  );
}
