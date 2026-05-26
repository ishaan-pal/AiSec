import { API_BASE } from "./constants/defaults";
import { apiFetch, ApiError } from "./utils/apiClient";

export { ApiError };

function formatApiError(detail) {
  if (Array.isArray(detail)) {
    return detail.map((e) => e.msg || JSON.stringify(e)).join("; ");
  }
  return typeof detail === "string" ? detail : JSON.stringify(detail);
}

async function parseApiError(res) {
  const body = await res.json().catch(() => ({}));
  throw new ApiError(formatApiError(body.detail) || res.statusText, {
    status: res.status,
    needsAuth: res.status === 401,
  });
}

async function apiJson(path, options = {}) {
  const res = await apiFetch(path, options);
  if (!res.ok) await parseApiError(res);
  return res.json();
}

export async function uploadModel(file) {
  const fd = new FormData();
  fd.append("file", file);
  return apiJson("/upload/model", { method: "POST", body: fd });
}

export async function uploadConfig(file) {
  const fd = new FormData();
  fd.append("file", file);
  return apiJson("/upload/config", { method: "POST", body: fd });
}

export async function uploadDataset(file) {
  const fd = new FormData();
  fd.append("file", file);
  return apiJson("/upload/dataset", { method: "POST", body: fd });
}

export async function submitEvaluate(payload) {
  return apiJson("/evaluate", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function submitDefend(payload) {
  return apiJson("/defend", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function getJobStatus(jobId) {
  const res = await apiFetch(`/job/${jobId}`);
  if (!res.ok) await parseApiError(res);
  return res.json();
}

const HEALTH_FETCH_MS = 8_000;

async function fetchHealthLive() {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), HEALTH_FETCH_MS);
  try {
    const liveRes = await apiFetch("/health/live", { signal: controller.signal });
    if (!liveRes.ok) {
      throw new Error(`Health check failed (${liveRes.status})`);
    }
    return liveRes.json();
  } finally {
    clearTimeout(timer);
  }
}

export async function getHealth(retries = 5) {
  let lastError;
  for (let attempt = 0; attempt < retries; attempt++) {
    try {
      return await fetchHealthLive();
    } catch (err) {
      lastError = err;
      if (err instanceof ApiError && err.needsAuth) throw err;
      if (attempt < retries - 1) {
        await new Promise((r) => setTimeout(r, 1200 * (attempt + 1)));
      }
    }
  }
  throw lastError;
}

export async function getPlatformStats() {
  return apiJson("/stats");
}

export async function listServerJobs(limit = 50) {
  return apiJson(`/jobs?limit=${limit}`);
}

export async function listUploads() {
  return apiJson("/upload");
}

export async function listAttacks() {
  return apiJson("/attacks");
}

export async function listDefenses() {
  return apiJson("/defenses");
}

export function modelDownloadUrl(jobId) {
  return `${API_BASE}/download/model/${jobId}`;
}

export function hardenedModelDownloadUrl(celeryJobId) {
  return modelDownloadUrl(celeryJobId);
}

export function defenseReportDownloadUrl(celeryJobId) {
  return `${API_BASE}/job/${celeryJobId}/download/defense-report`;
}
