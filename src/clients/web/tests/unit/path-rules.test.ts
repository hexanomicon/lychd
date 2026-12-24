/** Which rule applies when shared paths are nested. */
import { expect, it } from "vitest";
import { parentRule } from "#lib/nexus/paths/rules.ts";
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
