/** The Codex as every Nexus view sees it: its mode, its draft and when it changed. */
import { createContext } from "svelte";
import type { CodexApi, CodexStatus } from "#lib/api/codex.ts";
import { Resource } from "#lib/state/resource.svelte.ts";

export class Codex {
  /** Grows after every change. A resource that reads it loads again. */
  revision = $state(0);
  /** Whether the Review draft dialog is open. */
  reviewing = $state(false);
  readonly status: Resource<CodexStatus>;
  readonly #api: CodexApi;

  constructor(api: CodexApi) {
    this.#api = api;
    this.status = new Resource(() => {
      void this.revision;
      return api.status();
    });
  }

  /** Whether an edit is saved directly, instead of staged for the host. */
  get writable(): boolean {
    return this.status.data?.mode === "writable";
  }

  /** What has to happen before an addition takes effect, or undefined when it does so at once. */
  get waitsUntil(): string | undefined {
    if (!this.writable) return "the operator applies the draft on the host";
    return this.status.data?.restartOnly ? "Vessel restarts" : undefined;
  }

  /** Make a change that needs no dialog. */
  async run(change: () => Promise<void>): Promise<void> {
    await change();
    this.changed();
  }

  /** Take one change out of the draft. */
  discard(changeId: string): Promise<void> {
    return this.run(() => this.#api.discard(changeId));
  }

  /** Tell every view that a change was saved or discarded. */
  changed(): void {
    this.revision += 1;
  }
}

export const [getCodex, setCodex] = createContext<Codex>();
