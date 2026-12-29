import adapter from "@sveltejs/adapter-static";
import { sveltekit } from "@sveltejs/kit/vite";
import { svelteTesting } from "@testing-library/svelte/vite";
import { defineConfig } from "vitest/config";

/** Where `litestar run` serves Vessel during development. */
const vessel = "http://127.0.0.1:7134";

export default defineConfig({
  plugins: [
    // Vessel is a Python server, so Altar ships as static files with one HTML entry point.
    // Absolute asset links keep working when that page opens on a nested route.
    sveltekit({ adapter: adapter({ fallback: "index.html" }), paths: { relative: false } }),
    svelteTesting(),
  ],
  server: {
    host: "127.0.0.1",
    port: 5173,
    strictPort: true,
    // Only the API addresses. The pages under /nexus belong to Altar.
    proxy: { "/nexus/sandbox": vessel, "/nexus/codex": vessel },
  },
  test: {
    environment: "jsdom",
    include: ["tests/**/*.test.ts"],
    setupFiles: "tests/setup.ts",
    // The UI tests click through whole dialogs, which takes longer than the default 5 seconds on a busy machine.
    testTimeout: 20_000,
  },
});
