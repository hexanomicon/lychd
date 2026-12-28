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
  readonly discard: CodexApi["discard"];

  constructor(api: CodexApi) {
    this.discard = api.discard;
    this.status = new Resource(() => {
      void this.revision;
      return api.status();
    });
  }

  /** Tell every view that a change was saved or discarded. */
  changed(): void {
    this.revision += 1;
  }
}

export const [getCodex, setCodex] = createContext<Codex>();
