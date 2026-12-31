import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './tests',
  // The tests share one database, so they run one at a time.
  workers: 1,
  use: {
    baseURL: process.env.BASE_URL ?? 'http://localhost:8080',
    trace: 'retain-on-failure',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
});
