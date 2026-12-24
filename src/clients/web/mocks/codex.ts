/** The mock Codex API. Every view that stages changes adds its own list to `status`. */
import type { CodexApi } from "#lib/api/codex.ts";
import { stagedPathChanges } from "./paths.ts";
import type { Scenario } from "./scenarios.ts";
import { readCodex, writeCodex } from "./session.ts";

export function createCodexApi({ mode, reactor }: Scenario): CodexApi {
  return {
    async status() {
      return { mode, reactor, capturedAt: new Date().toISOString(), staged: stagedPathChanges(readCodex()) };
    },

    async discard(changeId) {
      const codex = readCodex();
      delete codex.draft[changeId];
      writeCodex(codex);
    },
  };
}
