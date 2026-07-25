import { useState, useEffect, useCallback, useRef } from "react";
import { getJobStatus, ApiError } from "./api";
import {
  JOBS_STORAGE_KEY,
  JOBS_STORAGE_VERSION,
  MAX_STORED_JOBS,
  POLL_INTERVAL_MS,
} from "./constants/defaults";

function loadJobs() {
  try {
    const raw = JSON.parse(localStorage.getItem(JOBS_STORAGE_KEY) || "null");
    if (!raw) return [];
    const list = Array.isArray(raw) ? raw : raw.jobs;
    return Array.isArray(list) ? list.slice(0, MAX_STORED_JOBS) : [];
  } catch {
    return [];
  }
}

function saveJobs(jobs) {
  localStorage.setItem(
    JOBS_STORAGE_KEY,
    JSON.stringify({ version: JOBS_STORAGE_VERSION, jobs: jobs.slice(0, MAX_STORED_JOBS) })
  );
}

export function useJobs() {
  const [jobs, setJobs] = useState(loadJobs);
  const jobsRef = useRef(jobs);

  useEffect(() => {
    jobsRef.current = jobs;
  }, [jobs]);

  useEffect(() => {
    saveJobs(jobs);
  }, [jobs]);

  const addJob = useCallback((job, meta = {}) => {
    setJobs((prev) => [
      {
        celery_id: job.job_id,
        type: job.type || "evaluate",
        session_id: meta.sessionId ?? null,
        model_id: meta.modelId ?? null,
        config_id: meta.configId ?? null,
        status: "queued",
        progress: "0%",
        message: "Waiting in queue...",
        submitted_at: new Date().toISOString(),
        result: null,
        error: null,
        label: job.label || "Evaluation",
      },
      ...prev,
    ]);
  }, []);

  const removeDefendForSession = useCallback((sessionId) => {
    if (!sessionId) return;
    setJobs((prev) =>
      prev.filter((j) => !(j.type === "defend" && j.session_id === sessionId))
    );
  }, []);

  useEffect(() => {
    let cancelled = false;

    async function tick() {
      const current = jobsRef.current;
      const hasRunning = current.some(
        (j) => j.status === "queued" || j.status === "running"
      );
      if (!hasRunning || cancelled) return;

      const updated = await Promise.all(
        current.map(async (job) => {
          if (job.status !== "queued" && job.status !== "running") return job;
          try {
            const data = await getJobStatus(job.celery_id);
            return {
              ...job,
              status: data.status,
              progress: data.progress || job.progress,
              message: data.message || job.message,
              result: data.result || null,
              error: data.status === "failed" ? data.message : null,
            };
          } catch (err) {
            if (err instanceof ApiError && err.needsAuth) {
              return {
                ...job,
                status: "failed",
                error: err.message,
                message: err.message,
              };
            }
            return job;
          }
        })
      );
      if (!cancelled) setJobs(updated);
    }

    tick();
    const id = setInterval(tick, POLL_INTERVAL_MS);
    return () => {
      cancelled = true;
      clearInterval(id);
    };
  }, []);

  const clearCompleted = useCallback(() => {
    setJobs((prev) =>
      prev.filter((j) => j.status !== "complete" && j.status !== "failed")
    );
  }, []);

  const clearAll = useCallback(() => {
    setJobs([]);
  }, []);

  return { jobs, addJob, removeDefendForSession, clearCompleted, clearAll };
}
