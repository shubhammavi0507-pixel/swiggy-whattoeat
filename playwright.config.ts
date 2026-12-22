import { defineConfig } from "@playwright/test";
const browserName = process.env.WTE_BROWSER || "chromium";
if (
  browserName !== "chromium" &&
  browserName !== "webkit" &&
  browserName !== "firefox"
)
  throw new Error("WTE_BROWSER must be chromium, firefox or webkit");

export default defineConfig({
  testDir: "tests/e2e",
  use: {
    baseURL: "http://127.0.0.1:3100",
    browserName,
    launchOptions:
      browserName === "chromium"
        ? { executablePath: process.env.CHROMIUM_PATH }
        : {},
  },
  workers: 2,
  projects: [
    { name: "mobile", use: { viewport: { width: 360, height: 800 } } },
    { name: "tablet", use: { viewport: { width: 820, height: 1100 } } },
    { name: "desktop", use: { viewport: { width: 1366, height: 900 } } },
  ],
  webServer: [
    {
      command:
        "uv run --project apps/api uvicorn app.main:app --app-dir apps/api --port 8100",
      url: "http://127.0.0.1:8100/v1/health/live",
      env: {
        INTENT_PROVIDER: "local",
        GEMINI_API_KEY: "",
        CATALOGUE_PROVIDER: "fixture",
        GROUP_DATABASE_URL: "",
        GROUP_DB_PATH: `/tmp/whattoeat-groups-${crypto.randomUUID()}/test.db`,
        ANALYTICS_GRANTS: "",
        SUPABASE_URL: "",
        SUPABASE_ANON_KEY: "",
        SUPABASE_PUBLISHABLE_KEY: "",
        ACCOUNT_DB_PATH: `/tmp/whattoeat-e2e-${crypto.randomUUID()}/accounts.db`,
      },
    },
    {
      command: "pnpm --filter web start -p 3100",
      url: "http://127.0.0.1:3100",
      env: { API_BASE_URL: "http://127.0.0.1:8100" },
    },
  ],
});
