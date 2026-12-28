/**
 * How access adds up, what is in force, and which changes Vessel refuses.
 * The views use these rules for early feedback, and the mock API uses them again when it saves.
 */
import type {
  Access,
  Grant,
  Holding,
  Permission,
  Scope,
  Sigil,
  SigilRequest,
  SignedInUser,
  User,
  Versions,
} from "#lib/api/access.ts";
import { isoDay } from "#lib/format.ts";
import { permissions } from "./permissions.ts";

/** No access at all. */
export const NOTHING: Holding = { owner: false, grants: [] };

export const permissionsIn = (access: Access): Permission[] => Object.keys(access) as Permission[];

const everything: Access = Object.fromEntries(permissions.map(({ id }) => [id, "all"]));

const widerScope = (a: Scope | undefined, b: Scope): Scope =>
  a === "all" || b === "all" ? "all" : [...new Set([...(a ?? []), ...b])];

const narrowerScope = (a: Scope, b: Scope): Scope => {
  if (a === "all") return b;
  return b === "all" ? a : a.filter((item) => b.includes(item));
};

/** Build an access from permissions, leaving out those that cover nothing. */
const accessFrom = (scopes: [Permission, Scope][]): Access =>
  Object.fromEntries(scopes.filter(([, scope]) => scope.length > 0));

/** Add up what several Sigils allow. */
export function widest(parts: Access[]): Access {
  const sum: Access = {};
  for (const part of parts) {
    for (const permission of permissionsIn(part)) sum[permission] = widerScope(sum[permission], part[permission]!);
  }
  return sum;
}

/** Keep only what both sides allow. */
const narrowest = (a: Access, b: Access): Access =>
  accessFrom(
    permissionsIn(a)
      .filter((permission) => b[permission])
      .map((permission) => [permission, narrowerScope(a[permission]!, b[permission]!)]),
  );

/** Whether one grant ends before another. A grant without an end date never ends. */
const endsBefore = (a: Grant, b: Grant): boolean => !!a.until && (!b.until || a.until < b.until);

const findGrant = (holding: Holding | undefined, sigil: string): Grant | undefined =>
  holding?.grants.find((grant) => grant.sigil === sigil);

/** What a user holds now, whatever the draft adds. */
export function holdingInForce({ active = NOTHING, draft = active }: Versions<Holding>): Holding {
  return {
    owner: active.owner && draft.owner,
    grants: active.grants.flatMap((grant) => {
      const kept = findGrant(draft, grant.sigil);
      return kept ? [{ ...grant, until: endsBefore(kept, grant) ? kept.until : grant.until }] : [];
    }),
  };
}

/**
 * What a user holds right after an edit is saved.
 * @param waits Whether additions wait for the host or for a restart.
 */
export const holdingOnceSaved = (user: Versions<Holding>, edited: Holding, waits: boolean): Holding =>
  waits ? holdingInForce({ active: user.active, draft: edited }) : edited;

/** What a user will hold once the host applies the draft. */
export const holdingAfterDraft = ({ active = NOTHING, draft = active }: Versions<Holding>): Holding => draft;

/** The holding a list shows: the one in force, or the draft of a user who is new. */
export const shownHolding = (user: Versions<Holding>): Holding =>
  user.active ? holdingInForce(user) : holdingAfterDraft(user);

/** What a Sigil allows now, whatever the draft adds. */
export const accessInForce = ({ active = {}, draft = active }: Versions<Access>): Access => narrowest(active, draft);

/** What a Sigil allows right after an edit is saved. `waits` is the same as for `holdingOnceSaved`. */
export const accessOnceSaved = (sigil: Versions<Access>, edited: Access, waits: boolean): Access =>
  waits ? accessInForce({ active: sigil.active, draft: edited }) : edited;

/** What a Sigil will allow once the host applies the draft. */
export const accessAfterDraft = ({ active = {}, draft = active }: Versions<Access>): Access => draft;

/** The access a list shows: the one in force, or the draft of a Sigil that is new. */
export const shownAccess = (sigil: Versions<Access>): Access =>
  sigil.active ? accessInForce(sigil) : accessAfterDraft(sigil);

/** Whether a grant is over. It still works on its end date. */
export const hasEnded = ({ until }: Pick<Grant, "until">): boolean => !!until && until < isoDay(new Date());

/**
 * Add up what a user may do.
 * @param holding The Owner role and the Sigils to count.
 * @param sigils Every Sigil.
 * @param version Reads a Sigil as it is in force, or as it will be after the draft.
 */
export function accessOf(holding: Holding, sigils: Sigil[], version: (sigil: Sigil) => Access = accessInForce): Access {
  if (holding.owner) return everything;
  const held = holding.grants.filter((grant) => !hasEnded(grant)).map(({ sigil }) => sigil);
  return widest(sigils.filter(({ id }) => held.includes(id)).map(version));
}

/** What a user may do now. Suspension leaves the Sigils in place, but none of them counts. */
export const accessNow = (user: User, sigils: Sigil[]): Access =>
  user.ended ? {} : accessOf(holdingInForce(user), sigils);

/** The difference between two holdings. */
interface HoldingChange {
  /** The role and the Sigils that are new or last longer. */
  given: Holding;
  /** The role and the Sigils that are gone. Their end dates no longer matter, so they are left out. */
  removed: Holding;
  /** The Sigils that end earlier, with their new end date. */
  shortened: Grant[];
}

export function compareHoldings(before: Holding, after: Holding): HoldingChange {
  const earlier = (grant: Grant): Grant | undefined => findGrant(before, grant.sigil);
  return {
    given: {
      owner: after.owner && !before.owner,
      grants: after.grants.filter((grant) => {
        const old = earlier(grant);
        return !old || endsBefore(old, grant);
      }),
    },
    removed: {
      owner: before.owner && !after.owner,
      grants: before.grants.filter(({ sigil }) => !findGrant(after, sigil)).map(({ sigil }) => ({ sigil })),
    },
    shortened: after.grants.filter((grant) => {
      const old = earlier(grant);
      return !!old && endsBefore(grant, old);
    }),
  };
}

const isEmpty = ({ owner, grants }: Holding): boolean => !owner && grants.length === 0;

/** Whether a change takes anything away, which happens at once. */
export const reduces = ({ removed, shortened }: HoldingChange): boolean => !isEmpty(removed) || shortened.length > 0;

export const sameHolding = (a: Holding, b: Holding): boolean => {
  const change = compareHoldings(a, b);
  return isEmpty(change.given) && !reduces(change);
};

/** The part of a scope that another scope does not cover. It is empty when everything is covered. */
export function beyond(scope: Scope = [], covered: Scope = []): Scope {
  if (covered === "all") return [];
  return scope === "all" ? "all" : scope.filter((item) => !covered.includes(item));
}

/** Whether an access allows nothing that another does not. */
const isWithin = (access: Access, limit: Access): boolean =>
  permissionsIn(access).every((permission) => beyond(access[permission], limit[permission]).length === 0);

export const sameAccess = (a: Access, b: Access): boolean => isWithin(a, b) && isWithin(b, a);

/** Whether the acting user holds everything in an access, so that they may give it. */
export const mayGive = ({ owner, access }: SignedInUser, given: Access): boolean => owner || isWithin(given, access);

/**
 * Explain why a user may not get a Sigil until a certain date, or return undefined when they may.
 * Keeping or shortening what the Codex or the draft already holds is always allowed.
 */
export function refuseGrant(
  grant: Grant,
  { active, draft }: Versions<Holding>,
  sigils: Sigil[],
  actor: SignedInUser,
): string | undefined {
  const known = [active, draft].flatMap((holding) => findGrant(holding, grant.sigil) ?? []);
  if (hasEnded(grant) && !known.some(({ until }) => until === grant.until)) {
    return "The access would end before it starts.";
  }
  if (known.some((old) => !endsBefore(old, grant))) return undefined;
  const sigil = sigils.find(({ id }) => id === grant.sigil);
  if (sigil?.state === "removed") return "This Sigil is being removed.";
  return sigil && mayGive(actor, accessAfterDraft(sigil))
    ? undefined
    : "Only a Sigil whose permissions you also hold can be given.";
}

/** A user as the Owner rules see them. Someone who is being added has no id and holds nothing yet. */
export type OwnerCandidate = Versions<Holding> & Partial<Pick<User, "id">>;

/**
 * Whether nobody else can act as an Owner now.
 * An invited Owner does not count, because the sign-in link may expire before anyone uses it.
 */
export const isLastOwner = (user: OwnerCandidate, users: User[]): boolean =>
  holdingInForce(user).owner &&
  !users.some((other) => other.id !== user.id && other.state === "active" && holdingInForce(other).owner);

/** Explain why a user cannot be suspended or removed, or return undefined when they can. */
export function refuseSuspension(user: User, users: User[], actor: SignedInUser): string | undefined {
  if (isLastOwner(user, users)) return "The last Owner who has signed in cannot be suspended or removed.";
  return user.id === actor.id ? "You cannot suspend yourself. Sign out a lost device instead." : undefined;
}

/** Explain why the acting user cannot create a sign-in link, or return undefined when they can. */
export const refuseLink = (user: Versions<Holding>, actor: SignedInUser): string | undefined =>
  user.active?.owner && !actor.owner ? "Only an Owner can create a sign-in link for another Owner." : undefined;

/** Explain why the Owner role may not be given or taken away, or return undefined when it may. */
export function refuseOwner(
  owner: boolean,
  user: OwnerCandidate,
  users: User[],
  actor: SignedInUser,
): string | undefined {
  if (!owner) return isLastOwner(user, users) ? "The last Owner who has signed in keeps the role." : undefined;
  const isKnown = !!user.active?.owner || !!user.draft?.owner;
  return isKnown || actor.owner ? undefined : "Only an Owner can make another Owner.";
}

/** Explain why Vessel would refuse a holding, or return undefined when it accepts it. */
export const refuseHolding = (
  { owner, grants }: Holding,
  user: OwnerCandidate,
  { users, sigils }: { users: User[]; sigils: Sigil[] },
  actor: SignedInUser,
): string | undefined =>
  refuseOwner(owner, user, users, actor) ??
  grants.map((grant) => refuseGrant(grant, user, sigils, actor)).find((refusal) => refusal);

/** Explain why a sign-in name cannot be used, and name the user who already has it. */
export function refuseSignInName(id: string, users: User[]): { message: string; existing?: User } | undefined {
  if (!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(id)) {
    return { message: "Use lowercase letters, digits and single hyphens." };
  }
  const existing = users.find((user) => user.id === id);
  return existing && { message: `Sign-in names are unique, and ${existing.name} already uses this one.`, existing };
}

/** Turn a name into the name of a Rune, such as `zoe-martin` for `Zoë Martin`. */
export const runeName = (name: string): string =>
  name
    .normalize("NFKD")
    .replace(/\p{Mark}/gu, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");

/** Explain why a Sigil cannot have a name, and return the Sigil that already uses it. */
export function refuseSigilName(
  { id, name }: Pick<SigilRequest, "id" | "name">,
  sigils: Sigil[],
): { message: string; existing?: Sigil } | undefined {
  if (!id && !runeName(name)) return { message: "Use at least one letter from a to z or a digit." };
  const isSame = (other: string | undefined): boolean => other?.toLowerCase() === name.toLowerCase();
  const existing = sigils.find((sigil) => {
    if (sigil.id === id) return false;
    return isSame(sigil.name) || isSame(sigil.draftText?.name) || (!id && sigil.id === runeName(name));
  });
  return existing && { message: `Sigil names are unique, and ${existing.name} already uses this one.`, existing };
}

/**
 * Explain why a Sigil may not include a permission, or return undefined when it may.
 * Keeping or narrowing what the Codex or the draft already allows is always possible.
 */
export function refusePermission(
  permission: Permission,
  scope: Scope,
  { active = {}, draft = {} }: Versions<Access>,
  actor: SignedInUser,
): string | undefined {
  if (scope.length === 0) return "Choose at least one item.";
  const added = beyond(beyond(scope, active[permission]), draft[permission]);
  return added.length === 0 || mayGive(actor, { [permission]: added })
    ? undefined
    : "Only permissions you also hold can be added.";
}

/** Explain why Vessel would refuse what a Sigil allows, or return undefined when it accepts it. */
export function refuseAccess(access: Access, sigil: Versions<Access>, actor: SignedInUser): string | undefined {
  const chosen = permissionsIn(access);
  if (!chosen.length) return "A Sigil needs at least one permission.";
  return chosen
    .map((permission) => refusePermission(permission, access[permission]!, sigil, actor))
    .find((refusal) => refusal);
}
