import { API_BASE } from "../constants/defaults";

export class ApiError extends Error {
  constructor(message, { status = 0, needsAuth = false } = {}) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.needsAuth = needsAuth;
  }
}

let tokenProvider = null;
let onUnauthorized = null;

export function setTokenProvider(fn) {
  tokenProvider = fn;
}

export function setUnauthorizedHandler(fn) {
  onUnauthorized = fn;
}

export async function getAuthHeaders(extra = {}) {
  const headers = { ...extra };
  if (tokenProvider) {
    const token = await tokenProvider();
    if (token) headers.Authorization = `Bearer ${token}`;
  }
  return headers;
}

export async function apiFetch(path, options = {}) {
  const headers = await getAuthHeaders(options.headers || {});
  if (options.body && !(options.body instanceof FormData)) {
    headers["Content-Type"] = headers["Content-Type"] || "application/json";
  }
  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (res.status === 401) {
    onUnauthorized?.();
    throw new ApiError("Please sign in to continue.", { status: 401, needsAuth: true });
  }
  return res;
}

export async function downloadAuthenticated(url, filename) {
  const res = await fetch(url, { headers: await getAuthHeaders() });
  if (res.status === 401) {
    onUnauthorized?.();
    throw new ApiError("Sign in required to download.", { status: 401, needsAuth: true });
  }
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new ApiError(body.detail || res.statusText, { status: res.status });
  }
  const blob = await res.blob();
  const objectUrl = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = objectUrl;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(objectUrl);
}
