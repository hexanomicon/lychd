/** Hands the Altar API to the views, so the app and the tests can each supply their own. */
import { createContext } from "svelte";
import type { CodexApi } from "./codex.ts";
import type { PathsApi } from "./paths.ts";

export interface AltarApi {
  /** The signed-in user. */
  user: { name: string };
  codex: CodexApi;
  paths: PathsApi;
}

export const [getApi, setApi] = createContext<AltarApi>();
