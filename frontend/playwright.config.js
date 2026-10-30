import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./tests",
  timeout: 90000,
  workers: 1,
  reporter: "list",
  use: {
    baseURL: process.env.DASHBOARD_URL || "http://localhost:8088",
    viewport: { width: 1440, height: 1000 },
    trace: "off",
  },
});
