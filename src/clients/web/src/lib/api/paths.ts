/** The paths that Vessel and its jobs can open, as Nexus › Paths needs them. */
import type { CodexState, StagedChange } from "./codex.ts";
import type { components } from "./openapi";

export type FolderListing = components["schemas"]["FolderListing"];
export type FolderEntry = components["schemas"]["FolderEntry"];

export type PathAccess = "read-only" | "read-write" | "closed";

export type PathStatus = CodexState | "active" | "missing" | "removal-staged" | "built-in";

export interface PathEntry {
  name: string;
  /** The configured path. A directory ends with a separator. */
  path: string;
  /** The absolute path on the host, which also identifies the entry. */
  resolvedPath: string;
  /** Where containers mount the path, when that differs from the host path. */
  mountPath?: string;
  /** Who set the rule. Only operator paths can be edited. */
  owner: "operator" | "lychd";
  /** The access in force, or the requested access when the whole path is new. */
  access: PathAccess;
  /** The access in the draft, when the path is already shared and has a staged change. */
  stagedAccess?: PathAccess;
  status: PathStatus;
  /** The draft change behind a staged status. */
  change?: StagedChange;
  /** Every container that can reach the path. */
  mountedIn: string[];
  usedBy: string[];
  /** The setting that holds the rule. */
  setting: string;
  /** When Vessel loaded the rule, as an ISO date and time. */
  loadedAt: string;
  /** Why LychD keeps its own path fixed. */
  fixedReason?: string;
  /** Whether write access is refused for everything inside this path. */
  writeProtected?: boolean;
  /** A risk the operator should know about. */
  warning?: string;
}

export interface EnforcementLayer {
  name: string;
  state: "active" | "unverified" | "not-configured" | "not-used";
}

export interface PathsSnapshot {
  /** The home directory behind `~`, without a separator at the end. */
  home: string;
  entries: PathEntry[];
  enforcement: {
    state: "verified" | "unverified" | "unavailable";
    layers: EnforcementLayer[];
    /** When the layers were last checked, as an ISO date and time. */
    checkedAt: string;
  };
}

// --8<-- [start:paths-api]
export interface ShareRequest {
  /** An absolute path, or one that begins with `~`. */
  path: string;
  access: Exclude<PathAccess, "closed">;
  /** Where containers mount the path. Leave it out to use the host path. */
  mountPath?: string;
}

/** Saving stages or saves the change, depending on the Codex mode. A refused or failed save rejects. */
export interface PathsApi {
  /** Whether a path can have a `mountPath`. */
  customMounts?: boolean;
  list(): Promise<PathsSnapshot>;
  /** List a directory on the host. Resolves to undefined when nothing exists there. */
  browse(folder: string, hidden: boolean): Promise<FolderListing | undefined>;
  /** Share a path, or change the access of one that is already shared. */
  share(request: ShareRequest): Promise<void>;
  /** Remove the rule of a path. `resolvedPath` identifies it. */
  stopSharing(resolvedPath: string): Promise<void>;
}
// --8<-- [end:paths-api]
