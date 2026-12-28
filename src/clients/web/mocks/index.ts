/** The mock Altar API. It needs no backend and stands in for Vessel until the real API exists. */
import type { AltarApi } from "#lib/api/context.ts";
import { createAccessMock } from "./access.ts";
import { createCodexApi } from "./codex.ts";
import { createPathsApi, pathsDraft } from "./paths.ts";
import { type Scenario, scenarios } from "./scenarios.ts";
import { createSaveCheck } from "./store.ts";

export function createMockApi(scenario: Scenario = scenarios.usual): AltarApi {
  const checkSave = createSaveCheck(scenario);
  const { user, draft, api } = createAccessMock(scenario, checkSave);
  return {
    user,
    codex: createCodexApi(scenario, [pathsDraft, draft], user.name),
    paths: createPathsApi(scenario, checkSave, user.name),
    access: api,
  };
}
