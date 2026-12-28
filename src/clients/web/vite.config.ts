import adapter from "@sveltejs/adapter-static";
import { sveltekit } from "@sveltejs/kit/vite";
import { svelteTesting } from "@testing-library/svelte/vite";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [
    // Vessel is a Python server, so Altar ships as static files with one HTML entry point.
    // Absolute asset links keep working when that page opens on a nested route.
    sveltekit({ adapter: adapter({ fallback: "index.html" }), paths: { relative: false } }),
    svelteTesting(),
  ],
  server: { host: "127.0.0.1", port: 5173, strictPort: true },
  test: {
    environment: "jsdom",
    include: ["tests/**/*.test.ts"],
    setupFiles: "tests/setup.ts",
    // The UI tests click through whole dialogs, which takes longer than the default 5 seconds on a busy machine.
    testTimeout: 20_000,
  },
});
