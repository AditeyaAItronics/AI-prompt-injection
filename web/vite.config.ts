/// <reference types="vitest/config" />
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  // e2e/ holds Playwright tests, run with npm run e2e
  test: { environment: "jsdom", globals: true, setupFiles: "./src/setupTests.ts", include: ["src/**/*.test.{ts,tsx}"] },
});
