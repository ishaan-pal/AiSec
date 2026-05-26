import { useState, useEffect } from "react";
import { getHealth } from "../api";
import { useAuth } from "../context/useAuth";
import {
  HEALTH_POLL_INTERVAL_MS,
  HEALTH_STARTUP_DELAY_MS,
} from "../constants/defaults";
import { ShieldIcon, JobsIcon, SpinnerIcon } from "./ui/Icons";

export function Header({ runningCount, onOpenJobs }) {
  const { user, firebaseAuthEnabled, signOut, setLoginOpen, stats } = useAuth();
  const [health, setHealth] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let intervalId;
    const fetchHealth = () =>
      getHealth(5)
        .then((h) => {
          setHealth(h);
          setLoading(false);
        })
        .catch(() => setLoading(false));

    const startId = setTimeout(() => {
      fetchHealth();
      intervalId = setInterval(fetchHealth, HEALTH_POLL_INTERVAL_MS);
    }, HEALTH_STARTUP_DELAY_MS);

    return () => {
      clearTimeout(startId);
      if (intervalId) clearInterval(intervalId);
    };
  }, []);

  const gpuShort = health?.gpu
    ?.replace(/^NVIDIA\s+/i, "")
    ?.replace(/\s+Laptop GPU$/i, "")
    ?.trim();

  return (
    <header className="sticky top-0 z-50 border-b border-surface-border/80 bg-surface/90 backdrop-blur-xl">
      <div className="max-w-6xl mx-auto px-4 sm:px-6 h-14 flex items-center justify-between gap-2 sm:gap-4">
        <div className="flex items-center gap-2 sm:gap-3 min-w-0">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-brand to-indigo-600 flex items-center justify-center text-white shadow-lg shadow-brand-glow flex-shrink-0">
            <ShieldIcon className="w-5 h-5" />
          </div>
          <div className="min-w-0">
            <h1 className="text-sm font-bold text-white tracking-tight truncate">
              AI Security Platform
            </h1>
            <p className="text-[11px] text-gray-500 hidden sm:block truncate">
              {stats?.database ? `DB: ${stats.database.split("/").pop()}` : "PostgreSQL / SQLite"}
              {stats?.jobs_total != null && ` · ${stats.jobs_total} jobs`}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-1.5 sm:gap-2">
          {loading ? (
            <span className="hidden sm:flex items-center gap-2 text-xs text-gray-600">
              <SpinnerIcon className="w-3.5 h-3.5" />
              Connecting…
            </span>
          ) : health ? (
            <div
              className="hidden lg:flex items-center gap-2 px-3 py-1.5 rounded-full
                             bg-surface-overlay border border-surface-border text-xs"
            >
              <span className="w-2 h-2 rounded-full bg-emerald-500" />
              <span className="text-gray-400">Online</span>
              {health.cuda_available && gpuShort && (
                <>
                  <span className="text-gray-700">|</span>
                  <span className="text-gray-500 font-mono truncate max-w-[100px]">{gpuShort}</span>
                </>
              )}
            </div>
          ) : (
            <span className="hidden sm:inline text-xs text-amber-500/90">Offline</span>
          )}

          {firebaseAuthEnabled && (
            user ? (
              <div className="flex items-center gap-2">
                <span
                  className="hidden md:inline text-xs text-gray-400 max-w-[140px] truncate"
                  title={user.email}
                >
                  {user.email}
                </span>
                <button type="button" onClick={signOut} className="btn-secondary text-xs py-1.5 px-3">
                  Sign out
                </button>
              </div>
            ) : (
              <button type="button" onClick={() => setLoginOpen(true)} className="btn-primary text-xs py-2 px-3">
                Sign in
              </button>
            )
          )}

          <button
            type="button"
            onClick={onOpenJobs}
            className="relative flex items-center gap-1.5 sm:gap-2 px-2.5 sm:px-3.5 py-2 rounded-xl
                       bg-surface-overlay border border-surface-border
                       hover:border-gray-500 text-sm text-gray-200 font-medium transition-all"
          >
            <JobsIcon className="w-4 h-4 text-gray-400" />
            <span className="hidden sm:inline">Jobs</span>
            {runningCount > 0 && (
              <span
                className="absolute -top-1.5 -right-1.5 min-w-[18px] h-[18px] px-1
                           bg-brand text-white text-[10px] font-bold rounded-full flex items-center justify-center"
              >
                {runningCount}
              </span>
            )}
          </button>
        </div>
      </div>
    </header>
  );
}
