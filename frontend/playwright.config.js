import { defineConfig } from "@playwright/test";
import { resolve } from "node:path";

const python = resolve(
  process.platform === "win32"
    ? "../.venv/Scripts/python.exe"
    : "../.venv/bin/python",
);
const backend = "http://127.0.0.1:18173";
export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  timeout: 45000,
  use: {
    baseURL: "http://127.0.0.1:14173",
    viewport: { width: 1360, height: 900 },
    trace: "retain-on-failure",
  },
  webServer: [
    {
      command: `"${python}" -m uvicorn backend.main:app --host 127.0.0.1 --port 18173`,
      cwd: "..",
      url: backend + "/api/v1/runs",
      env: { XAI_DASHBOARD_JOBS: resolve("test-results/jobs") },
      reuseExistingServer: false,
    },
    {
      command: "npm run dev -- --host 127.0.0.1 --port 14173 --strictPort",
      url: "http://127.0.0.1:14173/dashboard",
      env: { XAI_DEV_API_TARGET: backend, VITE_API_BASE_URL: "" },
      reuseExistingServer: false,
    },
  ],
});
