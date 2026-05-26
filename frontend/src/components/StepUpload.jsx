import { useState } from "react";
import { uploadModel, uploadConfig, uploadDataset, ApiError } from "../api";
import { FileDropZone } from "./ui/FileDropZone";
import { LoadingCard } from "./ui/LoadingSkeleton";
import { SpinnerIcon, ChevronRight } from "./ui/Icons";

function BrainIcon(props) {
  return (
    <svg {...props} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75">
      <path d="M9 4a3 3 0 00-3 3v1M15 4a3 3 0 013 3v1M9 8h6M7 12a5 5 0 1010 0 5 5 0 00-10 0z" strokeLinecap="round" />
    </svg>
  );
}

function ConfigIcon(props) {
  return (
    <svg {...props} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75">
      <circle cx="12" cy="12" r="3" />
      <path d="M12 2v2m0 16v2M4.93 4.93l1.41 1.41m11.32 11.32l1.41 1.41M2 12h2m16 0h2M4.93 19.07l1.41-1.41m11.32-11.32l1.41-1.41" strokeLinecap="round" />
    </svg>
  );
}

function DatasetIcon(props) {
  return (
    <svg {...props} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75">
      <path d="M4 7h16M4 12h16M4 17h10" strokeLinecap="round" />
      <rect x="2" y="4" width="20" height="16" rx="2" />
    </svg>
  );
}

export function StepUpload({ onUploaded }) {
  const [modelFile, setModelFile] = useState(null);
  const [configFile, setConfigFile] = useState(null);
  const [datasetFile, setDatasetFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState(null);

  const readyCount = [modelFile, configFile].filter(Boolean).length;
  const canSubmit = modelFile && configFile && !uploading;

  async function handleUpload() {
    if (!modelFile || !configFile) {
      setError("Model and config files are required.");
      return;
    }
    setUploading(true);
    setError(null);
    try {
      const uploads = await Promise.all([
        uploadModel(modelFile),
        uploadConfig(configFile),
        datasetFile ? uploadDataset(datasetFile) : Promise.resolve(null),
      ]);
      onUploaded({
        modelId: uploads[0].model_id,
        configId: uploads[1].config_id,
        datasetId: uploads[2] ? uploads[2].dataset_id : null,
        modelName: modelFile.name,
      });
    } catch (e) {
      if (e instanceof ApiError && e.needsAuth) {
        setError(
          `${e.message} Sign in from the header, or configure GOOGLE_APPLICATION_CREDENTIALS on the API.`
        );
      } else {
        setError(e.message);
      }
    } finally {
      setUploading(false);
    }
  }

  return (
    <div className="space-y-8 max-w-2xl mx-auto">
      <div className="text-center sm:text-left">
        <h2 className="text-2xl sm:text-3xl font-bold text-white tracking-tight">
          Upload your model
        </h2>
        <p className="text-gray-400 mt-2 text-sm sm:text-base max-w-lg">
          Bring a trained checkpoint and config JSON. We&apos;ll run adversarial attacks and
          optional hardening on your stack.
        </p>
      </div>

      <div className="glass-panel rounded-2xl p-5 sm:p-6 space-y-5">
        <div className="flex items-center justify-between text-xs text-gray-500 pb-1 border-b border-surface-border">
          <span>Setup checklist</span>
          <span className="font-mono text-gray-400">{readyCount}/2 required</span>
        </div>

        <FileDropZone
          label="Model weights"
          sublabel=".pth, .pt, or .safetensors"
          accept=".pth,.pt,.safetensors"
          file={modelFile}
          onChange={setModelFile}
          icon={BrainIcon}
          required
        />
        <FileDropZone
          label="Model config"
          sublabel="JSON — classes, input shape, framework, normalization"
          accept=".json"
          file={configFile}
          onChange={setConfigFile}
          icon={ConfigIcon}
          required
        />

        <details className="group rounded-xl border border-surface-border overflow-hidden">
          <summary className="px-4 py-3 text-sm text-gray-400 cursor-pointer hover:text-gray-200 hover:bg-surface-overlay/50 transition-colors list-none flex items-center justify-between">
            <span>Example config format</span>
            <ChevronRight className="w-4 h-4 transition-transform group-open:rotate-90" />
          </summary>
          <div className="px-4 pb-4 border-t border-surface-border bg-surface/50">
            <pre className="text-xs text-emerald-400/90 font-mono bg-black/30 rounded-lg p-4 overflow-x-auto mt-3 leading-relaxed">{`{
  "task": "image_classification",
  "framework": "pytorch",
  "num_classes": 10,
  "input_shape": [3, 32, 32],
  "normalization_mean": [0.4914, 0.4822, 0.4465],
  "normalization_std": [0.247, 0.2435, 0.2616]
}`}</pre>
          </div>
        </details>

        <FileDropZone
          label="Custom dataset"
          sublabel="Optional ZIP — train/ and test/ folders or class subdirs"
          accept=".zip"
          file={datasetFile}
          onChange={setDatasetFile}
          icon={DatasetIcon}
        />

        {uploading && <LoadingCard label="Validating model and uploading files…" />}

        {error && <p className="alert-error">{error}</p>}

        <button
          type="button"
          onClick={handleUpload}
          disabled={!canSubmit}
          className="btn-primary w-full py-3.5 text-base"
        >
          {uploading ? (
            <>
              <SpinnerIcon />
              Validating &amp; uploading…
            </>
          ) : (
            <>
              Continue to Red Team
              <ChevronRight className="w-5 h-5" />
            </>
          )}
        </button>
      </div>

      <div className="grid grid-cols-3 gap-3 text-center">
        {[
          { n: "1", t: "Upload", d: "Model + config" },
          { n: "2", t: "Attack", d: "FGSM, PGD, …" },
          { n: "3", t: "Defend", d: "Harden & download" },
        ].map((item) => (
          <div key={item.n} className="metric-card py-3">
            <p className="text-lg font-bold text-brand">{item.n}</p>
            <p className="text-xs font-medium text-gray-300 mt-1">{item.t}</p>
            <p className="text-[10px] text-gray-600">{item.d}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
