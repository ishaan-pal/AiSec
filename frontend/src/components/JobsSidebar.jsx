import { useState, useEffect } from "react";
import { ProgressBar } from "./ProgressBar";
import { StatusBadge } from "./StatusBadge";
import { EmptyState } from "./ui/EmptyState";
import { useAuth } from "../context/useAuth";
import { listServerJobs, listUploads, hardenedModelDownloadUrl } from "../api";
import { getTimeAgo } from "../utils/time";
import { formatBytes, formatDate, shortId } from "../utils/format";
import { downloadAuthenticated } from "../utils/apiClient";
import { TargetIcon, LockIcon, SpinnerIcon, DownloadIcon } from "./ui/Icons";

const TABS = [
  { id: "session", label: "This session" },
  { id: "server", label: "Server DB" },
  { id: "uploads", label: "Uploads" },
];

export function JobsSidebar({
  open,
  onClose,
  jobs,
  onViewReport,
  clearCompleted,
  clearAll,
}) {
  const { mustSignIn, setLoginOpen } = useAuth();
  const [tab, setTab] = useState("session");
  const [serverJobs, setServerJobs] = useState([]);
  const [uploads, setUploads] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const hasCompleted = jobs.some(
    (j) => j.status === "complete" || j.status === "failed"
  );

  useEffect(() => {
    if (!open || tab === "session") return undefined;
    if (mustSignIn) {
      const id = setTimeout(() => setError("Sign in to load server history."), 0);
      return () => clearTimeout(id);
    }
    const id = setTimeout(() => {
      setLoading(true);
      setError(null);
      const load =
        tab === "server"
          ? listServerJobs(80).then(setServerJobs)
          : listUploads().then(setUploads);
      load.catch((e) => setError(e.message)).finally(() => setLoading(false));
    }, 0);
    return () => clearTimeout(id);
  }, [open, tab, mustSignIn]);

  return (
    <>
      <div
        className={`fixed inset-0 z-50 bg-black/50 backdrop-blur-sm transition-opacity duration-300 ${
          open ? "opacity-100" : "opacity-0 pointer-events-none"
        }`}
        onClick={onClose}
        aria-hidden={!open}
      />

      <aside
        className={`fixed top-0 right-0 z-50 h-full w-full max-w-md bg-surface-raised border-l border-surface-border
                    shadow-2xl flex flex-col transition-transform duration-300 ease-out ${
          open ? "translate-x-0" : "translate-x-full"
        }`}
        aria-hidden={!open}
      >
        <div className="p-5 border-b border-surface-border">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="font-bold text-white">Activity</h2>
              <p className="text-xs text-gray-500 mt-0.5">Session queue &amp; SQLite history</p>
            </div>
            <button
              type="button"
              onClick={onClose}
              className="w-9 h-9 rounded-xl bg-surface-overlay border border-surface-border text-gray-400 hover:text-white"
            >
              ×
            </button>
          </div>
          <div className="flex gap-1 mt-4 p-1 rounded-xl bg-surface-overlay border border-surface-border">
            {TABS.map((t) => (
              <button
                key={t.id}
                type="button"
                onClick={() => setTab(t.id)}
                className={`flex-1 py-2 px-2 rounded-lg text-xs font-medium transition-all ${
                  tab === t.id
                    ? "bg-brand text-white shadow-sm"
                    : "text-gray-500 hover:text-gray-300"
                }`}
              >
                {t.label}
              </button>
            ))}
          </div>
        </div>

        {tab === "session" && (hasCompleted || jobs.length > 0) && (
          <div className="px-5 py-3 flex gap-2 border-b border-surface-border/80 bg-surface/50">
            {hasCompleted && (
              <button type="button" onClick={clearCompleted} className="btn-ghost text-xs">
                Clear completed
              </button>
            )}
            {jobs.length > 0 && (
              <button
                type="button"
                onClick={clearAll}
                className="btn-ghost text-xs text-red-400/80 hover:text-red-400"
              >
                Clear all
              </button>
            )}
          </div>
        )}

        <div className="flex-1 overflow-y-auto p-4 space-y-3">
          {tab === "session" && (
            <>
              {jobs.length === 0 ? (
                <EmptyState
                  icon={TargetIcon}
                  title="No session jobs"
                  description="Run Red Team or Blue Team in this browser tab."
                />
              ) : (
                jobs.map((job) => (
                  <SessionJobCard
                    key={job.celery_id}
                    job={job}
                    onViewReport={() => {
                      onViewReport(job);
                      onClose();
                    }}
                  />
                ))
              )}
            </>
          )}

          {tab === "server" && (
            <ServerJobsPanel
              loading={loading}
              error={error}
              jobs={serverJobs}
              mustSignIn={mustSignIn}
              onSignIn={() => setLoginOpen(true)}
            />
          )}

          {tab === "uploads" && (
            <UploadsPanel
              loading={loading}
              error={error}
              data={uploads}
              mustSignIn={mustSignIn}
              onSignIn={() => setLoginOpen(true)}
            />
          )}
        </div>
      </aside>
    </>
  );
}

function SessionJobCard({ job, onViewReport }) {
  const isDefend = job.type === "defend";
  const Icon = isDefend ? LockIcon : TargetIcon;
  const accent = isDefend ? "text-blueteam bg-blueteam/10" : "text-redteam bg-redteam/10";

  return (
    <div className="rounded-xl border border-surface-border bg-surface-overlay/30 p-4 space-y-3 hover:border-gray-600 transition-colors">
      <div className="flex items-start gap-3">
        <span
          className={`w-9 h-9 rounded-lg flex items-center justify-center flex-shrink-0 ${accent}`}
        >
          <Icon className="w-4 h-4" />
        </span>
        <div className="flex-1 min-w-0">
          <p className="text-sm font-medium text-gray-200 truncate">{job.label}</p>
          <p className="text-xs text-gray-600 mt-0.5">{getTimeAgo(job.submitted_at)}</p>
        </div>
        <StatusBadge status={job.status} pulse={job.status === "running"} />
      </div>
      <ProgressBar
        progress={job.status === "complete" ? "100" : job.progress}
        status={job.status}
      />
      {job.status === "complete" && job.result && job.type === "evaluate" && (
        <button
          type="button"
          onClick={onViewReport}
          className="text-xs font-medium text-brand hover:text-blue-300 transition-colors"
        >
          View report →
        </button>
      )}
      {job.status === "failed" && job.error && (
        <p className="text-xs text-red-400/90 line-clamp-2">{job.error}</p>
      )}
    </div>
  );
}

function ServerJobsPanel({ loading, error, jobs, mustSignIn, onSignIn }) {
  if (mustSignIn) {
    return (
      <EmptyState
        icon={LockIcon}
        title="Sign in required"
        description="Job history is stored per user in the database."
        action={
          <button type="button" onClick={onSignIn} className="btn-primary text-sm">
            Sign in
          </button>
        }
      />
    );
  }
  if (loading) {
    return (
      <div className="flex justify-center py-16 text-gray-500 gap-2">
        <SpinnerIcon /> Loading…
      </div>
    );
  }
  if (error) {
    return <p className="alert-error">{error}</p>;
  }
  if (!jobs.length) {
    return (
      <EmptyState
        icon={TargetIcon}
        title="No persisted jobs"
        description="Completed jobs are saved in PostgreSQL / SQLite on the server."
      />
    );
  }
  return jobs.map((row) => <ServerJobRow key={row.job_id} row={row} />);
}

function ServerJobRow({ row }) {
  const isDefend = row.job_type === "defend";
  const Icon = isDefend ? LockIcon : TargetIcon;
  const [downloading, setDownloading] = useState(false);

  async function downloadModel() {
    setDownloading(true);
    try {
      await downloadAuthenticated(
        hardenedModelDownloadUrl(row.job_id),
        `hardened_${shortId(row.job_id)}.pth`
      );
    } catch (e) {
      alert(e.message);
    } finally {
      setDownloading(false);
    }
  }

  return (
    <div className="rounded-xl border border-surface-border bg-surface-overlay/20 p-4 space-y-2">
      <div className="flex items-start gap-3">
        <span
          className={`w-8 h-8 rounded-lg flex items-center justify-center ${
            isDefend ? "text-blueteam bg-blueteam/10" : "text-redteam bg-redteam/10"
          }`}
        >
          <Icon className="w-4 h-4" />
        </span>
        <div className="flex-1 min-w-0">
          <p className="text-sm font-medium text-gray-200 capitalize">
            {row.job_type}
            <span className="text-gray-600 font-mono text-xs ml-2">{shortId(row.job_id)}</span>
          </p>
          <p className="text-[11px] text-gray-600">{formatDate(row.created_at)}</p>
        </div>
        <StatusBadge status={row.status} />
      </div>
      {row.status === "complete" && isDefend && row.artifact_path && (
        <button
          type="button"
          onClick={downloadModel}
          disabled={downloading}
          className="btn-secondary w-full text-xs py-2"
        >
          <DownloadIcon className="w-3.5 h-3.5" />
          {downloading ? "Downloading…" : "Download hardened model"}
        </button>
      )}
    </div>
  );
}

function UploadsPanel({ loading, error, data, mustSignIn, onSignIn }) {
  if (mustSignIn) {
    return (
      <EmptyState
        icon={LockIcon}
        title="Sign in required"
        description="Upload history is stored per user in the database."
        action={
          <button type="button" onClick={onSignIn} className="btn-primary text-sm">
            Sign in
          </button>
        }
      />
    );
  }
  if (loading) {
    return (
      <div className="flex justify-center py-16 text-gray-500 gap-2">
        <SpinnerIcon /> Loading…
      </div>
    );
  }
  if (error) {
    return <p className="alert-error">{error}</p>;
  }
  if (!data) return null;

  const sections = [
    { key: "models", label: "Models", items: data.models || [] },
    { key: "datasets", label: "Datasets", items: data.datasets || [] },
    { key: "configs", label: "Configs", items: data.configs || [] },
  ];

  const total = data.total ?? sections.reduce((n, s) => n + s.items.length, 0);
  if (total === 0) {
    return (
      <EmptyState
        icon={TargetIcon}
        title="No uploads indexed"
        description="Upload a model to populate the server database."
      />
    );
  }

  return sections.map(
    ({ key, label, items }) =>
      items.length > 0 && (
        <div key={key} className="space-y-2">
          <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wider px-1">
            {label} ({items.length})
          </h3>
          {items.map((item) => (
            <div
              key={item.id}
              className="rounded-lg border border-surface-border bg-surface-overlay/20 px-3 py-2.5"
            >
              <p className="text-sm text-gray-200 truncate font-medium">{item.filename}</p>
              <p className="text-[11px] text-gray-600 mt-0.5 font-mono">
                {item.id} · {formatBytes(item.size_bytes)} · {formatDate(item.uploaded_at)}
              </p>
            </div>
          ))}
        </div>
      )
  );
}
