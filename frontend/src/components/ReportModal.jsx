import { formatPercent } from "../utils/format";
import { VULN_COLORS } from "../constants/theme";
import { VulnBadge } from "./ui/VulnBadge";
import { AccuracyBar } from "./ui/AccuracyBar";

export function ReportModal({ job, onClose }) {
  if (!job?.result) return null;
  const { summary, attacks, config } = job.result;

  return (
    <div
      className="fixed inset-0 z-50 flex items-end sm:items-center justify-center p-0 sm:p-6
                 bg-black/60 backdrop-blur-md animate-fade-in"
      onClick={onClose}
      role="dialog"
      aria-modal="true"
    >
      <div
        className="bg-surface-raised border border-surface-border sm:rounded-2xl
                   w-full sm:max-w-2xl max-h-[92vh] sm:max-h-[88vh] overflow-hidden
                   shadow-2xl animate-slide-up flex flex-col"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-4 p-5 sm:p-6 border-b border-surface-border sticky top-0 bg-surface-raised/95 backdrop-blur z-10">
          <div>
            <h2 className="text-xl font-bold text-white">Evaluation report</h2>
            <p className="text-xs text-gray-500 mt-1 font-mono">
              {job.result.job_id}
              {job.result.timestamp &&
                ` · ${job.result.timestamp.slice(0, 19).replace("T", " ")} UTC`}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="w-9 h-9 rounded-xl bg-surface-overlay border border-surface-border
                       text-gray-400 hover:text-white hover:border-gray-500 transition-all text-lg leading-none"
            aria-label="Close"
          >
            ×
          </button>
        </div>

        <div className="overflow-y-auto p-5 sm:p-6 space-y-6">
          {config && (
            <div className="flex flex-wrap gap-2">
              {[
                ["Model", config.model],
                ["Dataset", config.dataset],
                ["Framework", config.framework],
                config.task && ["Task", config.task],
                config.modality && ["Modality", config.modality],
              ]
                .filter(Boolean)
                .map(([k, v]) => (
                  <span
                    key={k}
                    className="text-xs px-3 py-1.5 rounded-lg bg-surface-overlay border border-surface-border"
                  >
                    <span className="text-gray-500">{k} </span>
                    <span className="text-gray-200 font-mono">{v}</span>
                  </span>
                ))}
            </div>
          )}

          <VulnBadge level={summary.overall_vulnerability} size="lg" />

          <div className="grid grid-cols-3 gap-3">
            {[
              ["Clean accuracy", formatPercent(summary.clean_accuracy)],
              ["Attacks", summary.num_attacks_run],
              ["Samples", summary.total_samples],
            ].map(([label, value]) => (
              <div key={label} className="metric-card text-center">
                <p className="text-xs text-gray-500">{label}</p>
                <p className="text-lg font-bold text-white mt-1">{value}</p>
              </div>
            ))}
          </div>

          <div>
            <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">
              Per-attack breakdown
            </h3>
            <div className="space-y-3">
              {attacks?.map((atk) => (
                <div
                  key={atk.attack}
                  className="rounded-xl border border-surface-border bg-surface-overlay/40 p-4 space-y-3"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-white uppercase tracking-wide text-sm">
                      {atk.attack}
                    </span>
                    <span
                      className={`text-xs px-2.5 py-1 rounded-full border font-semibold ${
                        VULN_COLORS[atk.vulnerability_score] || ""
                      }`}
                    >
                      {atk.vulnerability_score}
                    </span>
                  </div>
                  <div className="grid grid-cols-3 gap-2 text-center">
                    <MiniStat label="Epsilon" value={atk.epsilon} />
                    <MiniStat
                      label="Adv. acc"
                      value={formatPercent(atk.adversarial_accuracy)}
                      highlight="text-orange-400"
                    />
                    <MiniStat
                      label="Success"
                      value={formatPercent(atk.attack_success_rate)}
                      highlight="text-red-400"
                    />
                  </div>
                  <AccuracyBar
                    cleanAcc={summary.clean_accuracy}
                    advAcc={atk.adversarial_accuracy}
                  />
                </div>
              ))}
            </div>
          </div>
        </div>

        <div className="p-4 border-t border-surface-border bg-surface/80">
          <button type="button" onClick={onClose} className="btn-primary w-full">
            Close report
          </button>
        </div>
      </div>
    </div>
  );
}

function MiniStat({ label, value, highlight = "text-gray-100" }) {
  return (
    <div className="rounded-lg bg-surface/80 py-2 px-1">
      <p className="text-[10px] text-gray-600">{label}</p>
      <p className={`text-xs font-bold mt-0.5 ${highlight}`}>{value}</p>
    </div>
  );
}
