/** The Codex state that every Nexus view shares. */

/** One change in the draft. It has no effect until the host applies the draft. */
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
}

export interface CodexStatus {
  /** Locked stages each edit for the host. Writable saves it directly. */
  mode: "locked" | "writable";
  /** When Nexus captured the values on screen, as an ISO date and time. */
  capturedAt: string;
  /** Reactor reports when a change takes effect. Without it, Nexus shows the last known state. */
  reactor: "connected" | "unreachable";
  staged: StagedChange[];
}

export interface CodexApi {
  status(): Promise<CodexStatus>;
  /** Take one change out of the draft. */
  discard(changeId: string): Promise<void>;
}
