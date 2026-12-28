/** Keeps the app, the mock API and the tests in their own folders. */
import { expect, it } from "vitest";

const appFiles = import.meta.glob<string>("/src/**/*.{ts,svelte}", {
  query: "?raw",
  import: "default",
  eager: true,
});

/** The root layout chooses which API the app uses, so it alone may import the mocks. */
const API_CHOICE = "/src/routes/+layout.svelte";
const MOCK_OR_TEST_IMPORT = /["'](?:#mocks|#tests|(?:\.\.\/)+(?:mocks|tests))\//;

it("keeps mocks and tests out of the app code", () => {
  const offenders = Object.entries(appFiles)
    .filter(([file, source]) => file !== API_CHOICE && MOCK_OR_TEST_IMPORT.test(source))
    .map(([file]) => file);

  expect(Object.keys(appFiles)).toContain(API_CHOICE);
  expect(offenders).toEqual([]);
});
