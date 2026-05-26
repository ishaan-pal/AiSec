import { useState } from "react";
import {
  submitDefend,
  hardenedModelDownloadUrl,
  defenseReportDownloadUrl,
} from "../api";
import { downloadAuthenticated } from "../utils/apiClient";
import { ProgressBar } from "./ProgressBar";
import { StatusBadge } from "./StatusBadge";
import { VulnBadge } from "./ui/VulnBadge";
import { AccuracyBar } from "./ui/AccuracyBar";
import { formatPercent } from "../utils/format";
import {
  DEFAULT_NB_EPOCHS,
  DEFAULT_NUM_SAMPLES,
  EPOCH_PRESETS,
} from "../constants/defaults";
import { SpinnerIcon, DownloadIcon, LockIcon, TargetIcon } from "./ui/Icons";
import { VULN_COLORS } from "../constants/theme";

function defendJobForSession(jobs, sessionId) {
  if (!sessionId) return null;
  return jobs.find((j) => j.type === "defend" && j.session_id === sessionId) ?? null;
}

export function StepDefend({
  uploadedFiles,
  evalJob,
  jobs,
  onDefendSubmitted,
  onRerunDefend,
  onViewReport,
  onReset,
}) {
  const [nbEpochs, setNbEpochs] = useState(DEFAULT_NB_EPOCHS);
  const [submitting, setSubmitting] = useState(false);
  const [downloading, setDownloading] = useState(null);
  const [error, setError] = useState(null);

  const currentEvalJob = jobs.find((j) => j.celery_id === evalJob?.job_id) || evalJob;
  const evalComplete = currentEvalJob?.status === "complete";
  const evalRunning =
    currentEvalJob?.status === "queued" || currentEvalJob?.status === "running";
  const evalResult = currentEvalJob?.result;

  const defendJob = defendJobForSession(jobs, uploadedFiles?.sessionId);
  const defendComplete = defendJob?.status === "complete";
  const defendRunning =
    defendJob?.status === "queued" || defendJob?.status === "running";
  const showLaunchForm = !defendJob || defendJob.status === "failed";

  const defendNumSamples =
    evalResult?.summary?.total_samples ??
    evalJob?.num_samples ??
    DEFAULT_NUM_SAMPLES;

  async function handleDefend() {
    setSubmitting(true);
    setError(null);
    try {
      const res = await submitDefend({
        model_id: uploadedFiles.modelId,
        config_id: uploadedFiles.configId,
        dataset_id: uploadedFiles.datasetId || undefined,
        nb_epochs: nbEpochs,
        num_samples: defendNumSamples,
      });
      onDefendSubmitted({
        ...res,
        type: "defend",
        label: `Defend · ${uploadedFiles.modelName}`,
      });
    } catch (e) {
      setError(e.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-white tracking-tight">Results &amp; defense</h2>
          <p className="text-gray-400 mt-1 text-sm">
            Review attack impact, then harden your model with adversarial training.
          </p>
        </div>
        <button type="button" onClick={onReset} className="btn-secondary text-sm self-start">
          New model
        </button>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        {/* Red Team card */}
        <article className="glass-panel rounded-2xl overflow-hidden">
          <div className="px-5 py-4 border-b border-surface-border flex items-center justify-between bg-redteam/5">
            <div className="flex items-center gap-3">
              <span className="w-10 h-10 rounded-xl bg-redteam/15 text-redteam flex items-center justify-center">
                <TargetIcon className="w-5 h-5" />
              </span>
              <div>
                <h3 className="font-semibold text-white">Red Team</h3>
                <p className="text-xs text-gray-500 truncate max-w-[200px]">
                  {uploadedFiles.modelName}
                </p>
              </div>
            </div>
            <StatusBadge
              status={currentEvalJob?.status || "queued"}
              pulse={evalRunning}
            />
          </div>

          <div className="p-5 space-y-4">
            <ProgressBar
              progress={evalComplete ? "100" : currentEvalJob?.progress}
              status={currentEvalJob?.status}
              label={currentEvalJob?.message || "Waiting for worker…"}
            />

            {evalRunning && (
              <div className="rounded-xl bg-brand/10 border border-brand/20 p-4 text-sm text-blue-200/90">
                Running on GPU — safe to close this tab. Progress syncs automatically.
              </div>
            )}

            {evalComplete && evalResult?.summary && (
              <div className="space-y-4 animate-fade-in">
                <VulnBadge level={evalResult.summary.overall_vulnerability} size="sm" />

                <div className="grid grid-cols-3 gap-2">
                  <Metric label="Clean accuracy" value={formatPercent(evalResult.summary.clean_accuracy)} />
                  <Metric
                    label="Worst attack"
                    value={evalResult.summary.worst_attack?.toUpperCase()}
                    accent="text-orange-400"
                  />
                  <Metric label="Samples" value={String(evalResult.summary.total_samples)} />
                </div>

                <div className="space-y-3">
                  {evalResult.attacks?.map((atk) => (
                    <div
                      key={atk.attack}
                      className="rounded-xl bg-surface-overlay/50 border border-surface-border p-3"
                    >
                      <div className="flex justify-between items-center mb-2">
                        <span className="text-xs font-bold text-gray-300 uppercase tracking-wide">
                          {atk.attack}
                        </span>
                        <span
                          className={`text-[10px] px-2 py-0.5 rounded-full border font-medium ${
                            VULN_COLORS[atk.vulnerability_score] || ""
                          }`}
                        >
                          {atk.vulnerability_score}
                        </span>
                      </div>
                      <AccuracyBar
                        cleanAcc={evalResult.summary.clean_accuracy}
                        advAcc={atk.adversarial_accuracy}
                      />
                    </div>
                  ))}
                </div>

                <button
                  type="button"
                  onClick={() => onViewReport(currentEvalJob)}
                  className="btn-secondary w-full"
                >
                  View full report
                </button>
              </div>
            )}
          </div>
        </article>

        {/* Blue Team card */}
        <article
          className={`glass-panel rounded-2xl overflow-hidden transition-opacity ${
            evalComplete ? "opacity-100" : "opacity-50 pointer-events-none"
          }`}
        >
          <div className="px-5 py-4 border-b border-surface-border flex items-center justify-between bg-blueteam/5">
            <div className="flex items-center gap-3">
              <span className="w-10 h-10 rounded-xl bg-blueteam/15 text-blueteam flex items-center justify-center">
                <LockIcon className="w-5 h-5" />
              </span>
              <div>
                <h3 className="font-semibold text-white">Blue Team</h3>
                <p className="text-xs text-gray-500">Adversarial training</p>
              </div>
            </div>
            {defendJob && (
              <StatusBadge status={defendJob.status} pulse={defendRunning} />
            )}
          </div>

          <div className="p-5 space-y-4">
            {!evalComplete && !evalRunning && (
              <p className="text-sm text-gray-500 text-center py-8">
                Complete Red Team evaluation to unlock defense.
              </p>
            )}

            {evalComplete && showLaunchForm && (
              <>
                <p className="text-sm text-gray-400">
                  Train against attacks for{" "}
                  <span className="text-white font-medium">{defendNumSamples}</span> samples
                  (same as evaluation).
                </p>
                <div>
                  <p className="text-xs text-gray-500 mb-2 font-medium">Training epochs</p>
                  <div className="grid grid-cols-4 gap-2">
                    {EPOCH_PRESETS.map((n) => (
                      <button
                        key={n}
                        type="button"
                        onClick={() => setNbEpochs(n)}
                        className={`py-2.5 rounded-xl text-sm font-semibold transition-all ${
                          nbEpochs === n
                            ? "bg-blueteam text-white shadow-lg shadow-indigo-500/25"
                            : "bg-surface-overlay border border-surface-border text-gray-400 hover:border-gray-500"
                        }`}
                      >
                        {n}
                      </button>
                    ))}
                  </div>
                </div>

                {error && (
                  <div className="text-sm text-red-300 bg-red-500/10 border border-red-500/20 rounded-xl p-3">
                    {error}
                  </div>
                )}

                <button
                  type="button"
                  onClick={handleDefend}
                  disabled={submitting}
                  className="w-full py-3.5 rounded-xl font-semibold text-white
                             bg-gradient-to-r from-indigo-600 to-blueteam hover:from-indigo-500
                             disabled:opacity-40 flex items-center justify-center gap-2"
                >
                  {submitting ? (
                    <>
                      <SpinnerIcon /> Starting defense…
                    </>
                  ) : (
                    "Launch Blue Team defense"
                  )}
                </button>
              </>
            )}

            {evalComplete && defendJob && !showLaunchForm && (
              <div className="space-y-4 animate-fade-in">
                <ProgressBar
                  progress={defendComplete ? "100" : defendJob.progress}
                  status={defendJob.status}
                  label={defendJob.message || "Defense pipeline"}
                />

                {defendJob.status === "failed" && defendJob.error && (
                  <p className="text-sm text-red-400">{defendJob.error}</p>
                )}

                {defendComplete && defendJob.result?.comparison && (
                  <div className="rounded-xl bg-emerald-500/5 border border-emerald-500/20 p-4 space-y-4">
                    <p className="text-sm font-semibold text-emerald-400">Hardening complete</p>
                    <div className="grid grid-cols-2 gap-3">
                      <div className="metric-card">
                        <p className="text-xs text-gray-500">Before</p>
                        <p className="text-xl font-bold text-orange-400 mt-1">
                          {formatPercent(
                            defendJob.result.comparison.adversarial_accuracy_before
                          )}
                        </p>
                        <p className="text-[10px] text-gray-600">adv. accuracy</p>
                      </div>
                      <div className="metric-card border-emerald-500/30">
                        <p className="text-xs text-gray-500">After</p>
                        <p className="text-xl font-bold text-emerald-400 mt-1">
                          {formatPercent(
                            defendJob.result.comparison.adversarial_accuracy_after
                          )}
                        </p>
                        <p className="text-[10px] text-gray-600">adv. accuracy</p>
                      </div>
                    </div>
                    <div className="flex flex-col gap-2">
                      <button
                        type="button"
                        disabled={downloading === "model"}
                        onClick={async () => {
                          setDownloading("model");
                          try {
                            await downloadAuthenticated(
                              hardenedModelDownloadUrl(defendJob.celery_id),
                              `hardened_${defendJob.celery_id.slice(0, 8)}.pth`
                            );
                          } catch (e) {
                            setError(e.message);
                          } finally {
                            setDownloading(null);
                          }
                        }}
                        className="flex items-center justify-center gap-2 w-full py-3 rounded-xl
                                   bg-emerald-600 hover:bg-emerald-500 text-white text-sm font-semibold transition-colors
                                   disabled:opacity-50"
                      >
                        <DownloadIcon />
                        {downloading === "model" ? "Downloading…" : "Download hardened model (.pth)"}
                      </button>
                      <button
                        type="button"
                        disabled={downloading === "report"}
                        onClick={async () => {
                          setDownloading("report");
                          try {
                            await downloadAuthenticated(
                              defenseReportDownloadUrl(defendJob.celery_id),
                              `defense_report_${defendJob.celery_id.slice(0, 8)}.json`
                            );
                          } catch (e) {
                            setError(e.message);
                          } finally {
                            setDownloading(null);
                          }
                        }}
                        className="btn-secondary w-full"
                      >
                        <DownloadIcon />
                        {downloading === "report" ? "Downloading…" : "Defense report (JSON)"}
                      </button>
                    </div>
                  </div>
                )}

                {(defendComplete || defendJob.status === "failed") && !defendRunning && (
                  <button
                    type="button"
                    onClick={() => {
                      onRerunDefend();
                      setError(null);
                    }}
                    className="btn-ghost w-full justify-center py-2 border border-surface-border rounded-xl"
                  >
                    ↻ Re-run defense
                  </button>
                )}
              </div>
            )}
          </div>
        </article>
      </div>
    </div>
  );
}

function Metric({ label, value, accent = "text-white" }) {
  return (
    <div className="metric-card text-center py-3">
      <p className="text-[10px] text-gray-500 uppercase tracking-wide">{label}</p>
      <p className={`text-sm font-bold mt-1 ${accent}`}>{value}</p>
    </div>
  );
}
