/** Hands the Altar API to the views, so the app and the tests can each supply their own. */
import { createContext } from "svelte";
import type { AccessApi, SignedInUser } from "./access.ts";
import type { CodexApi } from "./codex.ts";
import type { PathsApi } from "./paths.ts";

export interface AltarApi {
  user: SignedInUser;
  codex: CodexApi;
  paths: PathsApi;
  access: AccessApi;
}

export const [getApi, setApi] = createContext<AltarApi>();
