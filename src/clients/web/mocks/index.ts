/** The mock Altar API. It needs no backend and stands in for Vessel until the real API exists. */
import type { AltarApi } from "#lib/api/context.ts";
import { createCodexApi } from "./codex.ts";
import { createPathsApi } from "./paths.ts";
import { type Scenario, scenarios } from "./scenarios.ts";

export function createMockApi(scenario: Scenario = scenarios.usual): AltarApi {
  return {
    user: { name: "Magus" },
    codex: createCodexApi(scenario),
    paths: createPathsApi(scenario),
  };
}
