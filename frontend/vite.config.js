import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";
import { fileURLToPath } from "node:url";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, fileURLToPath(new URL(".", import.meta.url)), "");
  const API_TARGET = env.VITE_API_PROXY_TARGET || "http://127.0.0.1:8000";

  return {
    plugins: [react()],
    server: {
      port: 3000,
      strictPort: true,
      // Bind all interfaces so Windows can reach Vite via WSL localhost forwarding.
      host: "0.0.0.0",
      hmr: {
        host: "localhost",
        port: 3000,
        clientPort: 3000,
      },
      proxy: {
        "/api": {
          target: API_TARGET,
          changeOrigin: true,
          secure: false,
          timeout: 120_000,
          proxyTimeout: 120_000,
        },
      },
    },
  };
});
