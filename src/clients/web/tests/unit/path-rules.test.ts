/** Which rule applies when shared paths are nested, and when two of them claim one place in the containers. */
import { describe, expect, it } from "vitest";
import type { PathEntry, ShareRequest } from "#lib/api/paths.ts";
import { parentRule, refusalFor } from "#lib/nexus/paths/rules.ts";
import { createMockApi } from "#mocks/index.ts";

it.each([
  ["the nearest directory above it", "/home/magus/Projects/site/docs/", "~/Projects/site/"],
  ["its parent, not itself", "/home/magus/Projects/site/", "~/Projects/"],
  ["nothing when no directory above it is shared", "/home/magus/Music/", undefined],
  ["nothing from a sibling that starts with the same name", "/home/magus/Projects-old/", undefined],
])("inherits from %s", async (_, path, expected) => {
  const { entries } = await createMockApi().paths.list();

  expect(parentRule(path, entries)?.path).toBe(expected);
});

describe("one path inside containers for each shared path", () => {
  /** Check a request while Projects has the given changes. */
  async function refusal(request: Omit<ShareRequest, "access">, projects: Partial<PathEntry> = {}) {
    const snapshot = await createMockApi().paths.list();
    const entries = snapshot.entries.map((entry) => (entry.name === "Projects" ? { ...entry, ...projects } : entry));
    return refusalFor({ access: "read-only", ...request }, { ...snapshot, entries }, true)?.message;
  }

  it.each([
    ["the Mount as of another path", { mountPath: "/work/" }, { mountPath: "/work" }],
    ["the host path of another path", { mountPath: "/home/magus/Projects" }, {}],
    ["its own host path, where another path is mounted", {}, { mountPath: "/home/magus/Music" }],
  ])("refuses %s", async (_, request, projects) => {
    expect(await refusal({ path: "~/Music/", ...request }, projects)).toMatch(/^~\/Projects\/ is already mounted at/);
  });

  it.each([
    ["a path inside another mount", { mountPath: "/work/music" }, { mountPath: "/work" }],
    ["the place of a path whose removal is staged", { mountPath: "/work" }, { mountPath: "/work", status: "removal-staged" as const }],
  ])("allows %s", async (_, request, projects) => {
    expect(await refusal({ path: "~/Music/", ...request }, projects)).toBeUndefined();
  });
});
