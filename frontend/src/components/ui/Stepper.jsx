import { UploadIcon, TargetIcon, LockIcon, CheckIcon } from "./Icons";

const STEPS = [
  { id: "upload", label: "Upload", short: "Upload assets", Icon: UploadIcon },
  { id: "evaluate", label: "Red Team", short: "Attack simulation", Icon: TargetIcon },
  { id: "results", label: "Blue Team", short: "Harden model", Icon: LockIcon },
];

export function Stepper({ current, onNavigate }) {
  const currentIdx = STEPS.findIndex((s) => s.id === current);

  return (
    <nav className="glass-panel rounded-2xl p-4 sm:p-5" aria-label="Workflow progress">
      <ol className="flex items-center justify-between gap-2">
        {STEPS.map((step, i) => {
          const done = i < currentIdx;
          const active = step.id === current;
          const canClick = done && onNavigate;

          return (
            <li key={step.id} className="flex items-center flex-1 min-w-0 last:flex-none">
              <button
                type="button"
                disabled={!canClick}
                onClick={() => canClick && onNavigate(step.id)}
                className={`flex flex-col sm:flex-row items-center gap-2 sm:gap-3 w-full min-w-0 group
                  ${canClick ? "cursor-pointer" : "cursor-default"}`}
              >
                <div
                  className={`relative flex-shrink-0 w-10 h-10 rounded-xl flex items-center justify-center
                    transition-all duration-300 ${
                    active
                      ? "bg-brand text-white shadow-lg shadow-brand-glow scale-105"
                      : done
                      ? "bg-emerald-500/15 text-emerald-400 border border-emerald-500/30"
                      : "bg-surface-overlay text-gray-600 border border-surface-border"
                  }`}
                >
                  {done ? (
                    <CheckIcon className="w-5 h-5" />
                  ) : (
                    <step.Icon className={`w-5 h-5 ${active ? "" : "opacity-70"}`} />
                  )}
                  {active && (
                    <span className="absolute -inset-0.5 rounded-xl bg-brand/20 animate-pulse-soft -z-10" />
                  )}
                </div>
                <div className="hidden sm:block text-left min-w-0">
                  <p
                    className={`text-sm font-semibold truncate ${
                      active ? "text-white" : done ? "text-emerald-400/90" : "text-gray-500"
                    }`}
                  >
                    {step.label}
                  </p>
                  <p className="text-xs text-gray-600 truncate">{step.short}</p>
                </div>
              </button>
              {i < STEPS.length - 1 && (
                <div
                  className={`hidden sm:block flex-1 h-0.5 mx-3 rounded-full transition-colors duration-500 ${
                    i < currentIdx ? "bg-emerald-500/50" : "bg-surface-border"
                  }`}
                />
              )}
            </li>
          );
        })}
      </ol>
      <div className="sm:hidden mt-3 text-center">
        <p className="text-sm font-medium text-white">{STEPS[currentIdx]?.label}</p>
        <p className="text-xs text-gray-500">{STEPS[currentIdx]?.short}</p>
      </div>
    </nav>
  );
}
