export const API_BASE = import.meta.env.VITE_API_BASE ?? "/api/v1";

export const POLL_INTERVAL_MS = 3000;
export const HEALTH_POLL_INTERVAL_MS = 10000;
/** Delay first health poll so Uvicorn can finish booting when frontend starts early */
export const HEALTH_STARTUP_DELAY_MS = 2000;
export const JOBS_STORAGE_KEY = "aisec_jobs";
export const SESSION_STORAGE_KEY = "aisec_session";
export const JOBS_STORAGE_VERSION = 1;
export const MAX_STORED_JOBS = 50;

export const DEFAULT_NUM_SAMPLES = 256;
export const SAMPLE_SIZE_PRESETS = [64, 128, 256, 512];
export const EPOCH_PRESETS = [5, 10, 20, 50];
export const DEFAULT_NB_EPOCHS = 10;

/** Display metadata for known attacks; unknown IDs fall back to API name */
export const ATTACK_UI_META = {
  fgsm: {
    name: "FGSM",
    desc: "Fast Gradient Sign Method — single step, fast",
    speed: "Fast",
  },
  pgd: {
    name: "PGD",
    desc: "Projected Gradient Descent — iterative, stronger",
    speed: "Slow",
  },
};
