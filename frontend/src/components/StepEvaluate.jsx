import { useState, useEffect } from "react";
import { submitEvaluate, listAttacks, ApiError } from "../api";
import {
  ATTACK_UI_META,
  DEFAULT_NUM_SAMPLES,
  SAMPLE_SIZE_PRESETS,
} from "../constants/defaults";
import { LoadingSkeleton } from "./ui/LoadingSkeleton";
import { EmptyState } from "./ui/EmptyState";
import { SpinnerIcon, ChevronRight, TargetIcon } from "./ui/Icons";

export function StepEvaluate({ uploadedFiles, onSubmitted, onBack }) {
  const [numSamples, setNumSamples] = useState(DEFAULT_NUM_SAMPLES);
  const [attackOptions, setAttackOptions] = useState([]);
  const [selectedAttacks, setSelectedAttacks] = useState([]);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);
  const [loadingAttacks, setLoadingAttacks] = useState(true);

  useEffect(() => {
    listAttacks()
      .then((ids) => {
        const options = ids.map((id) => ({
          id,
          ...(ATTACK_UI_META[id] || {
            name: id.toUpperCase(),
            desc: `Registered attack: ${id}`,
            speed: null,
          }),
        }));
        setAttackOptions(options);
        setSelectedAttacks(ids.length ? [ids[0]] : []);
      })
      .catch(() => {
        const fallback = Object.entries(ATTACK_UI_META).map(([id, meta]) => ({
          id,
          ...meta,
        }));
        setAttackOptions(fallback);
        setSelectedAttacks(fallback.map((a) => a.id));
      })
      .finally(() => setLoadingAttacks(false));
  }, []);

  function toggleAttack(id) {
    setSelectedAttacks((prev) =>
      prev.includes(id) ? prev.filter((a) => a !== id) : [...prev, id]
    );
  }

  async function handleSubmit() {
    if (selectedAttacks.length === 0) {
      setError("Select at least one attack.");
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      const res = await submitEvaluate({
        model_id: uploadedFiles.modelId,
        config_id: uploadedFiles.configId,
        dataset_id: uploadedFiles.datasetId || undefined,
        attacks: selectedAttacks,
        num_samples: numSamples,
      });
      onSubmitted({
        ...res,
        type: "evaluate",
        label: `Evaluate · ${uploadedFiles.modelName}`,
        num_samples: numSamples,
      });
    } catch (e) {
      if (e instanceof ApiError && e.needsAuth) {
        setError(
          `${e.message} If you just signed in, ensure the API has GOOGLE_APPLICATION_CREDENTIALS set.`
        );
      } else {
        setError(e.message);
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4">
        <div>
          <button type="button" onClick={onBack} className="btn-ghost mb-3">
            ← Back to upload
          </button>
          <h2 className="text-2xl font-bold text-white tracking-tight flex items-center gap-2">
            <span className="w-9 h-9 rounded-xl bg-redteam/15 text-redteam flex items-center justify-center">
              <TargetIcon className="w-5 h-5" />
            </span>
            Red Team evaluation
          </h2>
          <p className="text-gray-400 mt-2 text-sm max-w-xl">
            Simulate adversarial attacks against{" "}
            <span className="text-gray-200 font-medium">{uploadedFiles.modelName}</span>.
            Attacks are loaded from the platform registry.
          </p>
        </div>
      </div>

      <div className="glass-panel rounded-2xl p-4 flex flex-wrap gap-2">
        <Tag label="Model" value={uploadedFiles.modelName} />
        <Tag label="Config" value={uploadedFiles.configId} mono />
        {uploadedFiles.datasetId && (
          <Tag label="Dataset" value={uploadedFiles.datasetId} mono />
        )}
      </div>

      <div className="grid lg:grid-cols-5 gap-6">
        <section className="lg:col-span-3 glass-panel rounded-2xl p-5 sm:p-6 space-y-4">
          <h3 className="text-sm font-semibold text-gray-300 uppercase tracking-wider">
            Attack methods
          </h3>

          {loadingAttacks ? (
            <LoadingSkeleton lines={4} className="py-4" />
          ) : attackOptions.length === 0 ? (
            <EmptyState
              icon={TargetIcon}
              title="No attacks available"
              description="The API returned no registered attacks. Check that the worker is running."
            />
          ) : (
            <div className="grid sm:grid-cols-2 gap-3">
              {attackOptions.map((atk) => {
                const selected = selectedAttacks.includes(atk.id);
                return (
                  <button
                    key={atk.id}
                    type="button"
                    onClick={() => toggleAttack(atk.id)}
                    className={`text-left p-4 rounded-xl border-2 transition-all duration-200 ${
                      selected
                        ? "border-redteam/50 bg-redteam/10 shadow-lg shadow-red-500/10"
                        : "border-surface-border bg-surface-overlay/30 hover:border-gray-600"
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <span className="font-bold text-white">{atk.name}</span>
                      <span
                        className={`w-5 h-5 rounded-md border flex items-center justify-center flex-shrink-0 transition-colors ${
                          selected
                            ? "bg-redteam border-redteam text-white"
                            : "border-gray-600"
                        }`}
                      >
                        {selected && (
                          <svg className="w-3 h-3" viewBox="0 0 12 12" fill="currentColor">
                            <path d="M10 3L4.5 8.5 2 6" stroke="currentColor" strokeWidth="2" fill="none" />
                          </svg>
                        )}
                      </span>
                    </div>
                    <p className="text-xs text-gray-500 mt-2 leading-relaxed">{atk.desc}</p>
                    {atk.speed && (
                      <span
                        className={`inline-block mt-2 text-[10px] font-semibold uppercase tracking-wide px-2 py-0.5 rounded ${
                          atk.speed === "Fast"
                            ? "bg-emerald-500/15 text-emerald-400"
                            : "bg-amber-500/15 text-amber-400"
                        }`}
                      >
                        {atk.speed}
                      </span>
                    )}
                  </button>
                );
              })}
            </div>
          )}
        </section>

        <section className="lg:col-span-2 space-y-4">
          <div className="glass-panel rounded-2xl p-5 sm:p-6 space-y-4">
            <h3 className="text-sm font-semibold text-gray-300 uppercase tracking-wider">
              Sample size
            </h3>
            <p className="text-xs text-gray-500">
              More samples improve statistical confidence but increase GPU time.
            </p>
            <div className="grid grid-cols-2 gap-2">
              {SAMPLE_SIZE_PRESETS.map((n) => (
                <button
                  key={n}
                  type="button"
                  onClick={() => setNumSamples(n)}
                  className={`py-3 rounded-xl text-sm font-semibold transition-all ${
                    numSamples === n
                      ? "bg-brand text-white shadow-lg shadow-brand-glow"
                      : "bg-surface-overlay border border-surface-border text-gray-400 hover:text-white hover:border-gray-500"
                  }`}
                >
                  {n.toLocaleString()}
                </button>
              ))}
            </div>
            <p className="text-center text-2xl font-bold text-white tabular-nums">
              {numSamples}
              <span className="text-sm font-normal text-gray-500 ml-1">samples</span>
            </p>
          </div>

          {error && <p className="alert-error">{error}</p>}

          <button
            type="button"
            onClick={handleSubmit}
            disabled={submitting || selectedAttacks.length === 0}
            className="w-full py-3.5 rounded-xl font-semibold text-white transition-all
                       bg-gradient-to-r from-red-600 to-red-500 hover:from-red-500 hover:to-red-400
                       shadow-lg shadow-red-500/20 disabled:opacity-40 disabled:shadow-none
                       flex items-center justify-center gap-2"
          >
            {submitting ? (
              <>
                <SpinnerIcon />
                Queuing on GPU…
              </>
            ) : (
              <>
                Launch evaluation
                <ChevronRight className="w-5 h-5" />
              </>
            )}
          </button>
        </section>
      </div>
    </div>
  );
}

function Tag({ label, value, mono }) {
  return (
    <span className="inline-flex items-center gap-2 px-3 py-1.5 rounded-lg bg-surface-overlay border border-surface-border text-xs">
      <span className="text-gray-500">{label}</span>
      <span className={`text-gray-200 ${mono ? "font-mono" : "font-medium"} truncate max-w-[140px]`}>
        {value}
      </span>
    </span>
  );
}
