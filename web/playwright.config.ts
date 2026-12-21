import { defineConfig } from "@playwright/test";

// Local smoke test: its own API (fake classifier, scripted agent, no Groq) and web server on spare ports,
// so it never reuses a dev server that calls real models.
const API_PORT = 8001;
const WEB_PORT = 5174;
const py = process.env.E2E_PYTHON ?? (process.platform === "win32" ? ".venv\\Scripts\\python.exe" : ".venv/bin/python");

export default defineConfig({
  testDir: "./e2e",
  use: { baseURL: `http://localhost:${WEB_PORT}` },
  webServer: [
    {
      command: `${py} -m alembic upgrade head && ${py} -m uvicorn server.main:create_app --factory --port ${API_PORT}`,
      cwd: "..",
      url: `http://localhost:${API_PORT}/health`,
      reuseExistingServer: false,
      env: {
        PLAYGROUND_AGENT: "scripted", FAKE_CLASSIFIER: "true", DATABASE_URL: "sqlite:///./e2e.db",
        CLEANUP_INTERVAL_S: "0", GROQ_API_KEY: "", WEB_ORIGIN: `http://localhost:${WEB_PORT}`,
      },
    },
    {
      // --bypass-lock: Vite allows one dev server per project; this one runs on its own port beside yours
      command: `npm run dev -- --port ${WEB_PORT} --strictPort --bypass-lock`,
      url: `http://localhost:${WEB_PORT}`,
      reuseExistingServer: false,
      env: { VITE_API_URL: `http://localhost:${API_PORT}` },
    },
  ],
});
