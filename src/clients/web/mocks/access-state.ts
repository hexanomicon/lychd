/** What the mock keeps about users and Sigils, and how it turns that into what the Access API returns. */
import type { AccessEvent, Grant, Holder, Holding, Sigil, User } from "#lib/api/access.ts";
import type { StagedChange } from "#lib/api/codex.ts";
import { formatList } from "#lib/format.ts";
import {
  compareHoldings,
  holdingAfterDraft,
  holdingInForce,
  reduces,
  sameHolding,
} from "#lib/nexus/access/rules.ts";
import { describeDifference, describeHolding, describeSigilChange } from "#lib/nexus/access/wording.ts";
import type { Entries, Pending } from "./codex.ts";
import type { SampleRun, Session, SigilRune, UserRune } from "./fixtures/access.ts";

export interface AccessData {
  /** Users by sign-in name. */
  users: Entries<UserRune>;
  /** Sigils by id. */
  sigils: Entries<SigilRune>;
  /** Users whose removal waits. It is kept apart, so an edit that was staged earlier returns with the access. */
  removals: Record<string, Pending<never>>;
  sessions: Record<string, Session>;
  runs: SampleRun[];
}

/** Identify a staged change among the changes of every view. */
export const userChangeId = (id: string): string => `users/${id}`;
export const sigilChangeId = (id: string): string => `sigils/${id}`;

const holdingOf = ({ owner, grants }: UserRune): Holding => ({ owner, grants });

/** Name what a holding includes. */
export function nameHolding({ sigils: { active, pending } }: AccessData, holding: Holding): string {
  const nameOf = (id: string): string => (active[id] ?? pending[id]?.value)?.name ?? id;
  const names = Object.keys({ ...active, ...pending }).map((id) => ({ id, name: nameOf(id) }));
  return formatList(describeHolding(holding, names));
}

/** Describe the change of a user that waits for the host. */
function stagedUser(data: AccessData, id: string): StagedChange | undefined {
  const active = data.users.active[id];
  const removal = data.removals[id];
  const waiting = removal ?? data.users.pending[id];
  if (!waiting || waiting.codex === "restart-required") return undefined;
  const planned = waiting.value;
  const isEnded = !!data.sessions[id]?.ended;
  return {
    id: userChangeId(id),
    view: "Users",
    subject: (active ?? planned)!.name,
    before: active ? nameHolding(data, active) || "No Sigil" : "Not a user",
    after: planned ? nameHolding(data, planned) || "No Sigil" : "Removed",
    stagedAt: waiting.at,
    stagedBy: waiting.by,
    needs: "manage-access",
    // Discarding an edit gives nothing back while the user is suspended.
    reduces: !!removal || (!isEnded && !!active && !!planned && reduces(compareHoldings(active, planned))),
  };
}

/** Describe the change of a Sigil that waits for the host. */
function stagedSigil({ sigils }: AccessData, id: string): StagedChange | undefined {
  const active = sigils.active[id];
  const waiting = sigils.pending[id];
  if (!waiting || waiting.codex === "restart-required") return undefined;
  const planned = waiting.value;
  const before = active?.access ?? {};
  const after = planned?.access ?? {};
  const isRenamed = active && planned && active.name !== planned.name;
  return {
    id: sigilChangeId(id),
    view: "Sigils",
    subject: (active ?? planned)!.name,
    before: active ? describeSigilChange(before, before) : "Not a Sigil",
    after: planned ? `${isRenamed ? `${planned.name}: ` : ""}${describeSigilChange(before, after)}` : "Removed",
    stagedAt: waiting.at,
    stagedBy: waiting.by,
    needs: "manage-access",
    reduces: describeDifference(before, after).length > 0,
  };
}

export const stagedChanges = (data: AccessData): StagedChange[] => [
  ...Object.keys({ ...data.users.pending, ...data.removals }).flatMap((id) => stagedUser(data, id) ?? []),
  ...Object.keys(data.sigils.pending).flatMap((id) => stagedSigil(data, id) ?? []),
];

/** @param signedIn The user whose first device is the one in use. */
export function usersIn(data: AccessData, signedIn: string): User[] {
  const { users, removals, sessions } = data;
  return Object.keys({ ...users.active, ...users.pending }).map((id) => {
    const active = users.active[id];
    const edit = users.pending[id];
    const removal = removals[id];
    const { devices, history, ...session } = sessions[id] ?? { devices: [], history: [] };
    const { name, note } = (active ?? edit?.value)!;
    const versions = {
      active: active && holdingOf(active),
      draft: edit?.value && !removal ? holdingOf(edit.value) : undefined,
    };

    const given = nameHolding(data, compareHoldings(holdingInForce(versions), holdingAfterDraft(versions)).given);
    const waiting: AccessEvent[] = [];
    if (removal) waiting.push({ at: removal.at, text: "Removal", by: removal.by, codex: removal.codex });
    else if (edit && given) waiting.push({ at: edit.at, text: `${given} given`, by: edit.by, codex: edit.codex });

    const accessState = removal ? "removed" : session.ended ? "suspended" : session.lastSeen ? "active" : "invited";
    return {
      id,
      name,
      note,
      ...versions,
      ...session,
      state: active && accessState,
      codex: (removal ?? edit)?.codex,
      change: stagedUser(data, id),
      devices: devices.map((device, index) => ({ ...device, current: id === signedIn && index === 0 })),
      history: [...waiting, ...history],
    };
  });
}

/** Say how a user holds a Sigil, or return undefined when they do not. */
function holderOf(user: User, sigil: string): Holder | undefined {
  const find = ({ grants }: Holding): Grant | undefined => grants.find((grant) => grant.sigil === sigil);
  const current = find(holdingInForce(user));
  const grant = current ?? find(holdingAfterDraft(user));
  if (!grant) return undefined;
  const ended = user.state === "suspended" || user.state === "removed" ? user.state : undefined;
  return { ...grant, id: user.id, name: user.name, state: ended ?? (current ? undefined : "staged") };
}

export function sigilsIn(data: AccessData, users: User[]): Sigil[] {
  const { active, pending } = data.sigils;
  return Object.keys({ ...active, ...pending }).map((id) => {
    const rune = active[id];
    const waiting = pending[id];
    const planned = waiting?.value;
    const { name, summary, custom } = (rune ?? planned)!;
    return {
      id,
      name,
      summary,
      custom,
      active: rune?.access,
      draft: waiting && (planned?.access ?? {}),
      draftText: planned && { name: planned.name, summary: planned.summary },
      state: rune && (waiting && !planned ? "removed" : "active"),
      codex: waiting?.codex,
      change: stagedSigil(data, id),
      heldBy: users.flatMap((user) => holderOf(user, id) ?? []),
    };
  });
}

/** Take a Sigil that no longer exists away from everyone. */
export function dropGrants({ users }: AccessData, sigil: string): void {
  const keep = (rune: UserRune): UserRune => ({
    ...rune,
    grants: rune.grants.filter((grant) => grant.sigil !== sigil),
  });
  for (const [id, rune] of Object.entries(users.active)) users.active[id] = keep(rune);
  for (const [id, { value, ...waiting }] of Object.entries(users.pending)) {
    const kept = value && keep(value);
    const current = users.active[id];
    if (kept && current && sameHolding(kept, current)) delete users.pending[id];
    else users.pending[id] = { ...waiting, value: kept };
  }
}
