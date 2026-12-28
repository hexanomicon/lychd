/** Who may use the instance and what each person may do, as Nexus › Access needs it. */
import type { CodexState, StagedChange } from "./codex.ts";

export type Permission =
  | "use-bridge"
  | "view-projects"
  | "create-projects"
  | "edit-projects"
  | "view-workflows"
  | "run-workflows"
  | "create-workflows"
  | "edit-workflows"
  | "approve-steps"
  | "view-all-runs"
  | "view-nexus"
  | "edit-sandbox"
  | "edit-animators"
  | "switch-soulstones"
  | "force-switch"
  | "manage-access"
  | "edit-a2a"
  | "use-applications";

/** What a permission covers: everything, or only the named items. */
export type Scope = "all" | string[];

/** What someone may do. A permission that is missing is denied. */
export type Access = Partial<Record<Permission, Scope>>;

export interface SignedInUser {
  id: string;
  name: string;
  /** An Owner has every permission, whatever `access` says. */
  owner: boolean;
  access: Access;
}

/**
 * A value in the active Codex and in the draft. A new entry has no active value, and an unchanged one has no draft.
 * Only what both allow is in force, because a reduction applies at once and an addition waits for the host.
 */
export interface Versions<T> {
  active?: T;
  draft?: T;
}

/** A Sigil that a user holds. */
export interface Grant {
  /** Id of the Sigil. */
  sigil: string;
  /** The last day it works, as an ISO date. */
  until?: string;
  /** When and by whom it was given. Vessel fills these in. */
  since?: string;
  givenBy?: string;
}

/** Everything that decides a user's access. */
export interface Holding {
  owner: boolean;
  grants: Grant[];
}

export interface Device {
  id: string;
  /** Browser and system. */
  name: string;
  kind: "computer" | "phone";
  /** How it connects: this computer or a named Tether peer. */
  via: string;
  /** Its last request, as an ISO date and time. */
  lastSeen: string;
  /** Whether it is the device in use. */
  current?: boolean;
}

/** A change to someone's access. */
export interface AccessEvent {
  at: string;
  text: string;
  by: string;
  /** What the change still waits for. Without it, the change is in force. */
  codex?: CodexState;
}

export type UserState = "active" | "invited" | "suspended" | "removed";

/** Work that stops when its user loses access. */
export interface Run {
  name: string;
  state: "running" | "queued" | "waiting";
}

/** How a suspension or a removal ended someone's access. */
export interface AccessEnd {
  at: string;
  by: string;
  /** How many devices were signed out. */
  devices: number;
  runs: Run[];
}

export interface User extends Versions<Holding> {
  /** The sign-in name. It names the user's Rune and never changes. */
  id: string;
  name: string;
  note?: string;
  /** Whether the user can sign in. A user who exists only in the draft has no state yet. */
  state?: UserState;
  codex?: CodexState;
  change?: StagedChange;
  /** Set while the user is suspended or removed. */
  ended?: AccessEnd;
  /** The last request from any device, as an ISO date and time. */
  lastSeen?: string;
  /** When the unused sign-in link stops working. */
  linkExpiresAt?: string;
  devices: Device[];
  /** The latest changes first. */
  history: AccessEvent[];
}

/** A user who holds a Sigil. */
export interface Holder extends Grant {
  id: string;
  name: string;
  /** Why the user cannot use the Sigil now. */
  state?: "staged" | "suspended" | "removed";
}

export interface SigilText {
  name: string;
  /** One line that tells the Sigil apart. */
  summary?: string;
}

export interface Sigil extends SigilText, Versions<Access> {
  /** It names the Sigil's Rune and never changes, even when the name does. */
  id: string;
  /** Whether it was created on this instance, rather than at setup. */
  custom: boolean;
  /** A Sigil that exists only in the draft has no state yet. */
  state?: "active" | "removed";
  codex?: CodexState;
  change?: StagedChange;
  /** The name and summary in the draft. */
  draftText?: SigilText;
  heldBy: Holder[];
}

// --8<-- [start:access-api]
/** A user to add. The sign-in name becomes the id. */
export type NewUser = Holding & Pick<User, "id" | "name" | "note">;

/** A Sigil to save. Without an id it is a new one. */
export type SigilRequest = SigilText & { id?: string; access: Access };

/** An edit that can take access away: from one user, or from everyone who holds a Sigil. */
export type AccessEdit = { user: string; holding: Holding } | { sigil: string; access: Access };

/** What stops for one user when an edit takes access away. */
export interface Impact {
  /** The user's name. */
  user: string;
  runs: Run[];
  /** Workflows that need the lost access, so the user can no longer start them. */
  workflows: string[];
}

export interface SignInLink {
  url: string;
  expiresAt: string;
}

/** A network from which a device can open Altar. It still has to sign in. */
export interface Reach {
  name: string;
  open: boolean;
  /** The devices that were let in by name. */
  peers?: string[];
}

export interface AccessApi {
  /** Everyone who can sign in. It takes **Manage access**. */
  users(): Promise<User[]>;
  sigils(): Promise<Sigil[]>;
  /** The projects and workflows that a permission can name. */
  items(): Promise<Record<"projects" | "workflows", string[]>>;
  reach(): Promise<Reach[]>;
  /** What an edit would stop, for each user it affects. It changes nothing. */
  impact(edit: AccessEdit): Promise<Impact[]>;

  addUser(user: NewUser): Promise<void>;
  /** Replace what a user holds. What it takes away ends at once, and what it adds is staged or saved. */
  editSigils(userId: string, holding: Holding): Promise<void>;
  /** End a user's access at once. `remove` also takes the user out of the Codex. */
  suspend(userId: string, remove: boolean): Promise<void>;
  /** Lift a suspension, and discard the removal that came with it. */
  restore(userId: string): Promise<void>;
  /** End the session of one device. Without a device, end every session except the one in use. */
  signOut(userId: string, deviceId?: string): Promise<void>;
  /** Create a link that works once. It replaces an unused one, and nobody can read it again. */
  createSignInLink(userId: string): Promise<SignInLink>;

  /** Create or replace a Sigil. Permissions it loses end at once for every holder. */
  saveSigil(request: SigilRequest): Promise<void>;
  /** Remove a custom Sigil. Its access ends at once for every holder. */
  removeSigil(sigilId: string): Promise<void>;
}
// --8<-- [end:access-api]
