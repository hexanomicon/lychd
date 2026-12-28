/** States that need a special deployment to appear. Open one with `?mock=writable` in the address. */
import type { CodexStatus } from "#lib/api/codex.ts";
import type { sampleAccess, sampleUsers } from "./fixtures/access.ts";

export interface Scenario {
  mode: CodexStatus["mode"];
  restartOnly: boolean;
  reactor: CodexStatus["reactor"];
  /** How many saves fail before one succeeds. */
  failingSaves: number;
  signedIn: keyof typeof sampleUsers;
  /** Which sample people and Sigils exist. */
  access: keyof typeof sampleAccess;
}

const usual: Scenario = {
  mode: "locked",
  restartOnly: false,
  reactor: "connected",
  failingSaves: 0,
  signedIn: "magus",
  access: "usual",
};

export const scenarios = {
  usual,
  writable: { ...usual, mode: "writable" },
  "restart-only": { ...usual, mode: "writable", restartOnly: true },
  "save-fails": { ...usual, failingSaves: 1 },
  "reactor-down": { ...usual, reactor: "unreachable" },
  "as-viewer": { ...usual, signedIn: "lin" },
  "as-manager": { ...usual, signedIn: "ada" },
  solo: { ...usual, access: "solo" },
  "draft-refused": { ...usual, access: "refused" },
} satisfies Record<string, Scenario>;

/** Read the scenario from the query string of the page address. */
export function scenarioFrom(search: string): Scenario {
  const name = new URLSearchParams(search).get("mock") ?? "usual";
  return Object.hasOwn(scenarios, name) ? scenarios[name as keyof typeof scenarios] : usual;
}
