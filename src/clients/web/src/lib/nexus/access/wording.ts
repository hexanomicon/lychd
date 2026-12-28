/** The words and colours Users and Sigils use. */
import type {
  Access,
  Grant,
  Holder,
  Holding,
  Impact,
  Run,
  Scope,
  Sigil,
  SigilRequest,
  User,
  UserState,
  Versions,
} from "#lib/api/access.ts";
import type { CodexState } from "#lib/api/codex.ts";
import type { PreviewLine } from "#lib/components/dialog/change-preview.ts";
import { formatDay, formatLastSeen, formatList } from "#lib/format.ts";
import { codexStateLabels, type StatusLabel } from "#lib/nexus/codex/status.ts";
import { permissions } from "./permissions.ts";
import {
  accessAfterDraft,
  accessInForce,
  accessOf,
  accessOnceSaved,
  beyond,
  compareHoldings,
  hasEnded,
  holdingInForce,
  holdingOnceSaved,
  permissionsIn,
} from "./rules.ts";

const stateLabels: Record<UserState, StatusLabel> = {
  active: { text: "Active", tone: "green" },
  invited: { text: "Invited", tone: "blue" },
  suspended: { text: "Suspended", tone: "red" },
  removed: { text: "Removed", tone: "red" },
};

/** The status chips of a user or a Sigil: its state, and what the Codex still waits for. */
export const statusOf = ({ state, codex }: { state?: UserState; codex?: CodexState }): StatusLabel[] => [
  ...(state ? [stateLabels[state]] : []),
  ...(codex ? [codexStateLabels[codex]] : []),
];

/** What it takes to name a Sigil by its id. */
type Names = Pick<Sigil, "id" | "name" | "state">[];

export function nameOfSigil(id: string, sigils: Names): string {
  const sigil = sigils.find((candidate) => candidate.id === id);
  return `${sigil?.name ?? id}${sigil?.state === "removed" ? " (removed)" : ""}`;
}

/** Name a grant with its end date, such as `Member until 31 Dec`. */
const describeGrant = ({ sigil, until }: Grant, sigils: Names): string =>
  [nameOfSigil(sigil, sigils), ...(until ? [`until ${formatDay(until)}`] : [])].join(" ");

/** Name everything a user holds, one entry for the role and each Sigil. */
export const describeHolding = ({ owner, grants }: Holding, sigils: Names): string[] => [
  ...(owner ? ["Owner"] : []),
  ...grants.map((grant) => describeGrant(grant, sigils)),
];

/** Say when a user was last here, or how long the sign-in link still works. */
export function describeLastSeen(user: User): string {
  if (user.lastSeen) return formatLastSeen(user.lastSeen);
  return user.state === "invited" ? describeLink(user) : "—";
}

export function describeLink({ linkExpiresAt }: Pick<User, "linkExpiresAt">): string {
  if (!linkExpiresAt) return "No link yet";
  return new Date(linkExpiresAt) < new Date() ? "Link expired" : `Link until ${formatDay(linkExpiresAt)}`;
}

export const describeHolders = (holders: Holder[]): string =>
  holders.map(({ name, state }) => (state ? `${name} (${state})` : name)).join(", ") || "Nobody yet";

/** Say when a grant began and when it ends. */
export function describeTerm({ since, givenBy, until }: Grant): string {
  const start = since ? [`Since ${formatDay(since)}`, ...(givenBy ? [`by ${givenBy}`] : [])] : ["Not in force yet"];
  const end = until ? [`${hasEnded({ until }) ? "ended" : "until"} ${formatDay(until)}`] : [];
  return [...start, ...end].join(" · ");
}

export const countDevices = (count: number): string => (count === 1 ? "1 device" : `${count} devices`);

export const runLabels: Record<Run["state"], StatusLabel> = {
  running: { text: "Stopped", tone: "red" },
  queued: { text: "Cancelled", tone: "neutral" },
  waiting: { text: "Cancelled", tone: "neutral" },
};

/** Word a permission as the end of a sentence, such as `edit workflows (Update docs)`. */
function describePermission(label: string, scope: Scope): string {
  const text = label.charAt(0).toLowerCase() + label.slice(1);
  return scope === "all" ? text : `${text} (${scope.join(", ")})`;
}

/** Name what one access allows and another does not. */
export function describeDifference(more: Access, less: Access): string[] {
  return permissions.flatMap(({ id, label }) => {
    const rest = beyond(more[id], less[id]);
    if (!rest.length) return [];
    const kept = rest === "all" && less[id] ? ` other than ${formatList(less[id] as string[])}` : "";
    return describePermission(label, rest) + kept;
  });
}

/** Mark a permission that an edit adds, removes or changes. */
export function markOf(before: Scope | undefined, after: Scope | undefined): StatusLabel | undefined {
  if (!before) return after && { text: "Added", tone: "violet" };
  if (!after) return { text: "Removed", tone: "red" };
  const isSame = !beyond(before, after).length && !beyond(after, before).length;
  return isSame ? undefined : { text: "Changed", tone: "violet" };
}

/** Say what a user will be able to do once a change has taken effect. */
export function previewAccess(name: string, holding: Holding, sigils: Sigil[]): PreviewLine {
  if (holding.owner) return { tone: "good", text: `${name} can do everything, including managing access.` };
  const abilities = describeDifference(accessOf(holding, sigils, accessAfterDraft), {});
  return abilities.length
    ? { tone: "good", text: `${name} can ${formatList(abilities)}.` }
    : { tone: "info", text: `${name} sees only Settings.` };
}

/** What an edit changes at once, and what has to wait for the host or for a restart. */
export interface EditPreview {
  now: PreviewLine[];
  later: PreviewLine[];
}

/**
 * Say what an edit of someone's Sigils does.
 * @param waits Whether additions wait for the host or for a restart.
 */
export function previewHolding(
  user: Versions<Holding> & Pick<User, "name">,
  edited: Holding,
  sigils: Sigil[],
  waits: boolean,
): EditPreview {
  const { name } = user;
  const before = holdingInForce(user);
  const after = holdingOnceSaved(user, edited, waits);
  const { given, removed, shortened } = compareHoldings(before, after);
  const now: PreviewLine[] = [];
  const later: PreviewLine[] = [];
  const describeGift = (names: string[]): PreviewLine[] => [
    { tone: "good", text: `${name} gets ${formatList(names)}.` },
    previewAccess(name, edited, sigils),
  ];

  const lostSigils = describeHolding(removed, sigils);
  if (lostSigils.length) {
    const lost = describeDifference(accessOf(before, sigils), accessOf(after, sigils));
    now.push(
      { tone: "warning", text: `${name} loses ${formatList(lostSigils)}.` },
      lost.length
        ? { tone: "warning", text: `${name} can no longer ${formatList(lost)}.` }
        : { tone: "info", text: `What ${name} still holds allows the same.` },
    );
  }
  for (const { sigil, until } of shortened) {
    now.push({ tone: "warning", text: `${nameOfSigil(sigil, sigils)} ends after ${formatDay(until!)}.` });
  }
  const givenNow = describeHolding(given, sigils);
  if (givenNow.length && waits) now.push({ tone: "good", text: `${name} gets ${formatList(givenNow)} back.` });
  else if (givenNow.length) now.push(...describeGift(givenNow));

  const givenLater = describeHolding(compareHoldings(after, edited).given, sigils);
  if (givenLater.length) later.push(...describeGift(givenLater));
  return { now, later };
}

/**
 * Say what an edit of a Sigil does for the users who hold it.
 * @param sigil The Sigil before the edit. It is undefined for a new one.
 * @param waits Whether additions wait for the host or for a restart.
 */
export function previewSigil(sigil: Sigil | undefined, edited: SigilRequest, waits: boolean): EditPreview {
  const holders = formatList((sigil?.heldBy ?? []).filter(({ state }) => !state).map(({ name }) => name));
  const who = holders || "its holders";
  const before = accessInForce(sigil ?? {});
  const after = accessOnceSaved(sigil ?? {}, edited.access, waits);
  const lines = (tone: PreviewLine["tone"], verb: string, abilities: string[]): PreviewLine[] =>
    abilities.length ? [{ tone, text: `This Sigil ${verb} ${who} ${formatList(abilities)}.` }] : [];

  const renamed = sigil && edited.name !== (sigil.draftText ?? sigil).name;
  const naming: PreviewLine[] = renamed ? [{ tone: "info", text: `Its name becomes ${edited.name}.` }] : [];
  return {
    now: [
      ...lines("warning", "no longer lets", describeDifference(before, after)),
      ...lines("good", "lets", describeDifference(after, before)),
      ...(waits ? [] : naming),
    ],
    later: [...lines("good", "lets", describeDifference(edited.access, after)), ...(waits ? naming : [])],
  };
}

/** Name the work that an edit stops, for each user it affects. */
export const describeImpact = (impacts: Impact[]): PreviewLine[] =>
  impacts.flatMap(({ user, runs, workflows }) => {
    const stopped = runs.filter(({ state }) => state === "running").map(({ name }) => name);
    const cancelled = runs
      .filter(({ state }) => state !== "running")
      .map(({ name, state }) => `${name} (${state === "queued" ? "queued" : "waiting for approval"})`);
    return [
      ...(stopped.length ? [`Stops ${user}'s ${formatList(stopped)} at the next action.`] : []),
      ...(cancelled.length ? [`Cancels ${user}'s ${formatList(cancelled)}.`] : []),
      ...(workflows.length ? [`Loom marks ${formatList(workflows)} as unavailable for ${user}.`] : []),
    ].map((text) => ({ tone: "warning" as const, text }));
  });

/** Sum a Sigil up in the draft, such as `6 permissions, without use applications`. */
export function describeSigilChange(before: Access, after: Access): string {
  const count = permissionsIn(after).length;
  const added = describeDifference(after, before);
  const removed = describeDifference(before, after);
  return [
    `${count} ${count === 1 ? "permission" : "permissions"}`,
    ...(added.length ? [`with ${formatList(added)}`] : []),
    ...(removed.length ? [`without ${formatList(removed)}`] : []),
  ].join(", ");
}
