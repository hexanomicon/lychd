/** States that need a special deployment to appear. Open one with `?mock=writable` in the address. */
import type { CodexStatus } from "#lib/api/codex.ts";

export interface Scenario {
  mode: CodexStatus["mode"];
  reactor: CodexStatus["reactor"];
  /** How many saves fail before one succeeds. */
  failingSaves: number;
}

const usual: Scenario = { mode: "locked", reactor: "connected", failingSaves: 0 };

export const scenarios = {
  usual,
  writable: { ...usual, mode: "writable" },
  "save-fails": { ...usual, failingSaves: 1 },
  "reactor-down": { ...usual, reactor: "unreachable" },
} satisfies Record<string, Scenario>;

/** Read the scenario from the query string of the page address. */
export function scenarioFrom(search: string): Scenario {
  const name = new URLSearchParams(search).get("mock") ?? "usual";
  return Object.hasOwn(scenarios, name) ? scenarios[name as keyof typeof scenarios] : usual;
}
