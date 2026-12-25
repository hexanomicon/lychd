/** The mock Codex. It keeps what is saved but not active yet, and gathers the draft of every view. */
import type { CodexApi, CodexState, CodexStatus, StagedChange } from "#lib/api/codex.ts";
import type { Scenario } from "./scenarios.ts";

/** A saved change that is not active yet. Without a value, it removes the entry. */
export interface Pending<T> {
  value?: T;
  codex: CodexState;
  at: string;
  by: string;
}

/** The entries of one kind: those Vessel uses, and those that wait. */
export interface Entries<T> {
  active: Record<string, T>;
  pending: Record<string, Pending<T>>;
}

/** Whether a change waits for the host or for a restart. */
export const waits = ({ mode, restartOnly }: Scenario): boolean => mode === "locked" || restartOnly;

/** Describe a change that waits from now on. */
export const pendingSince = <T>({ mode }: Scenario, by: string, value?: T): Pending<T> => ({
  value,
  codex: mode === "locked" ? "staged" : "restart-required",
  at: new Date().toISOString(),
  by,
});

/** Save an entry, or remove it when there is no value. It stays pending unless the Codex applies it at once. */
export function saveEntry<T>(
  scenario: Scenario,
  { active, pending }: Entries<T>,
  id: string,
  value: T | undefined,
  by: string,
  isSame: (a: T, b: T) => boolean,
): void {
  const current = active[id];
  delete pending[id];
  if (!waits(scenario)) {
    if (value) active[id] = value;
    else delete active[id];
    // Going back to the active entry needs no change, so it only stops waiting.
  } else if (!current || !value || !isSame(current, value)) {
    pending[id] = pendingSince(scenario, by, value);
  }
}

/** The part of the draft that one view keeps. */
export interface DraftPart {
  staged(): StagedChange[];
  /** Take a change out of the draft, for the user with this name. */
  discard(changeId: string, userName: string): void;
  attention?(): CodexStatus["attention"];
}

export function createCodexApi(
  { mode, restartOnly, reactor }: Scenario,
  parts: DraftPart[],
  userName: string,
): CodexApi {
  return {
    async status() {
      return {
        mode,
        restartOnly,
        reactor,
        capturedAt: new Date().toISOString(),
        staged: parts.flatMap((part) => part.staged()),
        attention: parts.flatMap((part) => part.attention?.() ?? []),
      };
    },

    async discard(changeId) {
      parts.find((part) => part.staged().some(({ id }) => id === changeId))?.discard(changeId, userName);
    },
  };
}
