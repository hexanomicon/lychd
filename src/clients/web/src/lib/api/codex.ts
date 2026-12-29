/** The Codex state that every Nexus view shares. */
import type { Permission } from "./access.ts";

/** Why a saved change does not match the active Codex yet. */
export type CodexState = "staged" | "restart-required" | "out-of-date";

/** One change in the draft. Except for access it takes away, it has no effect until the host applies the draft. */
export interface StagedChange {
  id: string;
  /** The Nexus view the change was made in, such as Paths. */
  view: string;
  /** What the change is about, such as a path. */
  subject: string;
  /** The value in force and the value in the draft, in words. */
  before: string;
  after: string;
  /** When the change was staged, as an ISO date and time. */
  stagedAt: string;
  stagedBy: string;
  /** The permission it takes to discard the change. */
  needs: Permission;
  /** Whether it takes access away. That part is already in force, so discarding the change gives the access back. */
  reduces?: boolean;
}

export interface CodexStatus {
  /** Locked stages each edit for the host. Writable saves it directly. */
  mode: "locked" | "writable";
  /** Whether a writable Codex takes effect only when Vessel restarts. */
  restartOnly: boolean;
  /** When Nexus captured the values on screen, as an ISO date and time. */
  capturedAt: string;
  /** Reactor reports when a change takes effect. When it is unreachable, Nexus shows the last known state. */
  reactor: "connected" | "unreachable" | "not-used";
  staged: StagedChange[];
  /** What someone should look at, by the label of the Nexus view that shows it. */
  attention: { view: string; reason: string }[];
}

export interface CodexApi {
  status(): Promise<CodexStatus>;
  /** Take one change out of the draft. */
  discard(changeId: string): Promise<void>;
}
