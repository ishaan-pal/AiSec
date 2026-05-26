import { useState, useRef } from "react";
import { UploadIcon, CheckIcon } from "./Icons";

export function FileDropZone({
  label,
  sublabel,
  accept,
  file,
  onChange,
  icon: IconComp,
  required = false,
}) {
  const [dragOver, setDragOver] = useState(false);
  const inputRef = useRef(null);

  function handleDrop(e) {
    e.preventDefault();
    setDragOver(false);
    const f = e.dataTransfer.files?.[0];
    if (f) onChange(f);
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-2">
        <label className="text-sm font-medium text-gray-300 flex items-center gap-2">
          {IconComp && (
            <span className="w-7 h-7 rounded-lg bg-surface-overlay border border-surface-border flex items-center justify-center text-gray-400">
              <IconComp className="w-4 h-4" />
            </span>
          )}
          {label}
          {required && <span className="text-red-400 text-xs font-normal">Required</span>}
        </label>
        {file && (
          <span className="flex items-center gap-1 text-xs text-emerald-400 font-medium">
            <CheckIcon className="w-3.5 h-3.5" />
            Ready
          </span>
        )}
      </div>

      <div
        role="button"
        tabIndex={0}
        onKeyDown={(e) => e.key === "Enter" && inputRef.current?.click()}
        onClick={() => inputRef.current?.click()}
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
        className={`relative rounded-2xl border-2 border-dashed px-5 py-6 transition-all duration-200 cursor-pointer
          ${
            file
              ? "border-emerald-500/40 bg-emerald-500/5"
              : dragOver
              ? "border-brand bg-brand/5 scale-[1.01]"
              : "border-surface-border bg-surface-overlay/40 hover:border-gray-500 hover:bg-surface-overlay/70"
          }`}
      >
        <input
          ref={inputRef}
          type="file"
          accept={accept}
          className="hidden"
          onChange={(e) => onChange(e.target.files?.[0] || null)}
        />

        <div className="flex items-center gap-4">
          <div
            className={`w-12 h-12 rounded-xl flex items-center justify-center flex-shrink-0 transition-colors ${
              file ? "bg-emerald-500/15 text-emerald-400" : "bg-surface-raised text-gray-500"
            }`}
          >
            {file ? <CheckIcon className="w-6 h-6" /> : <UploadIcon className="w-6 h-6" />}
          </div>
          <div className="flex-1 min-w-0">
            {file ? (
              <>
                <p className="text-sm font-semibold text-gray-100 truncate">{file.name}</p>
                <p className="text-xs text-gray-500 mt-0.5">
                  {(file.size / 1024 / 1024).toFixed(2)} MB · Click or drop to replace
                </p>
              </>
            ) : (
              <>
                <p className="text-sm text-gray-300">
                  <span className="text-brand font-medium">Click to browse</span>
                  <span className="text-gray-500"> or drag and drop</span>
                </p>
                <p className="text-xs text-gray-600 mt-1">{sublabel}</p>
              </>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
