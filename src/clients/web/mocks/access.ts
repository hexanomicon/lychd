/** The mock Access API. A reduction of access applies at once, and an addition waits, as in Vessel. */
import type {
  Access,
  AccessApi,
  AccessEdit,
  Holding,
  Impact,
  Permission,
  Sigil,
  SignedInUser,
  User,
} from "#lib/api/access.ts";
import { can } from "#lib/nexus/access/permissions.ts";
import {
  accessNow,
  accessOf,
  accessOnceSaved,
  compareHoldings,
  holdingInForce,
  holdingOnceSaved,
  NOTHING,
  refuseAccess,
  refuseHolding,
  refuseLink,
  refuseSigilName,
  refuseSignInName,
  refuseSuspension,
  runeName,
  sameAccess,
  sameHolding,
} from "#lib/nexus/access/rules.ts";
import {
  type AccessData,
  dropGrants,
  nameHolding,
  sigilChangeId,
  sigilsIn,
  stagedChanges,
  userChangeId,
  usersIn,
} from "./access-state.ts";
import { type DraftPart, pendingSince, saveEntry, waits } from "./codex.ts";
import {
  sampleAccess,
  sampleItems,
  sampleReach,
  type SigilRune,
  type UserRune,
  workflowNeeds,
} from "./fixtures/access.ts";
import type { Scenario } from "./scenarios.ts";
import { createStore } from "./store.ts";

const DAY = 86_400_000;

/** Whether an access allows a permission for one item, such as a workflow. */
const allows = (access: Access, permission: Permission, item: string): boolean =>
  access[permission] === "all" || !!access[permission]?.includes(item);

/**
 * Create the users and Sigils of one scenario.
 * @returns The person who is signed in, their part of the draft, and the API.
 */
export function createAccessMock(
  scenario: Scenario,
  checkSave: () => void,
): { user: SignedInUser; draft: DraftPart; api: AccessApi } {
  const { signedIn, access: start } = scenario;
  const store = createStore<AccessData>(`altar-mock-access-${start}`, sampleAccess[start]);

  /** Read everything a request needs. */
  function read(): { data: AccessData; users: User[]; sigils: Sigil[]; actor: SignedInUser } {
    const data = store.read();
    const users = usersIn(data, signedIn);
    const sigils = sigilsIn(data, users);
    const self = users.find(({ id }) => id === signedIn)!;
    const actor = { id: self.id, name: self.name, owner: holdingInForce(self).owner, access: accessNow(self, sigils) };
    return { data, users, sigils, actor };
  }

  /** Keep the data, and stop the runs whose user may no longer do what they need. */
  function write(data: AccessData): void {
    const users = usersIn(data, signedIn);
    const sigils = sigilsIn(data, users);
    const access = new Map(users.map((user) => [user.id, accessNow(user, sigils)]));
    data.runs = data.runs.filter(({ user, needs, name }) => allows(access.get(user) ?? {}, needs, name));
    store.write(data);
  }

  /** Refuse a request as Vessel does, whatever the dialog allowed. */
  function check(actor: SignedInUser, refusal: string | undefined): void {
    const message = can(actor, "manage-access") ? refusal : "This takes the permission Manage access.";
    if (message) throw new Error(message);
    checkSave();
  }

  function record(data: AccessData, userId: string, text: string, by: string): void {
    const session = (data.sessions[userId] ??= { devices: [], history: [] });
    session.history.unshift({ at: new Date().toISOString(), text, by });
  }

  /** Save what a user holds, and note what changed at once. */
  function saveUser(data: AccessData, id: string, rune: UserRune, by: string): void {
    const { active, pending } = data.users;
    const versions = () => ({ active: active[id], draft: pending[id]?.value });
    const before = holdingInForce(versions());

    const known = [active[id], pending[id]?.value].flatMap((each) => each?.grants ?? []);
    const grants = rune.grants.map(({ sigil, until }) => {
      const old = known.find((grant) => grant.sigil === sigil);
      // A Sigil that waits has no start yet. It begins when the change takes effect.
      const start = waits(scenario) ? {} : { since: new Date().toISOString(), givenBy: by };
      return { ...start, ...old, sigil, until };
    });
    saveEntry(scenario, data.users, id, { ...rune, grants }, by, sameHolding);

    const { given, removed, shortened } = compareHoldings(before, holdingInForce(versions()));
    const changes: [Holding, string][] = [
      [removed, "removed"],
      [{ owner: false, grants: shortened }, "set"],
      [given, "given"],
    ];
    for (const [holding, verb] of changes) {
      const names = nameHolding(data, holding);
      if (names) record(data, id, `${names} ${verb}`, by);
    }
  }

  function impactOf(edit: AccessEdit): Impact[] {
    const { data, users, sigils } = read();
    const edited = sigils.map((sigil) =>
      "sigil" in edit && sigil.id === edit.sigil
        ? { ...sigil, active: accessOnceSaved(sigil, edit.access, waits(scenario)), draft: undefined }
        : sigil,
    );
    return users.flatMap((user) => {
      const holding =
        "user" in edit && user.id === edit.user
          ? holdingOnceSaved(user, edit.holding, waits(scenario))
          : holdingInForce(user);
      const before = accessNow(user, sigils);
      const after = user.ended ? {} : accessOf(holding, edited);
      const isLost = (permission: Permission, item: string): boolean =>
        allows(before, permission, item) && !allows(after, permission, item);

      const runs = data.runs
        .filter((run) => run.user === user.id && isLost(run.needs, run.name))
        .map(({ name, state }) => ({ name, state }));
      const workflows = Object.keys(workflowNeeds).filter((name) => isLost(workflowNeeds[name]!, name));
      return runs.length || workflows.length ? [{ user: user.name, runs, workflows }] : [];
    });
  }

  function restore(data: AccessData, userId: string, by: string): void {
    delete data.sessions[userId]?.ended;
    delete data.removals[userId];
    record(data, userId, "Access restored", by);
  }

  const draft: DraftPart = {
    staged: () => stagedChanges(store.read()),

    discard(changeId, by) {
      const data = store.read();
      const userId = Object.keys({ ...data.users.pending, ...data.removals }).find(
        (id) => userChangeId(id) === changeId,
      );
      const sigilId = Object.keys(data.sigils.pending).find((id) => sigilChangeId(id) === changeId);
      if (sigilId) {
        delete data.sigils.pending[sigilId];
        if (!data.sigils.active[sigilId]) dropGrants(data, sigilId);
      } else if (userId && data.removals[userId]) {
        restore(data, userId, by);
      } else if (userId) {
        delete data.users.pending[userId];
        if (data.users.active[userId]) record(data, userId, "Staged change discarded", by);
        else delete data.sessions[userId];
      }
      write(data);
    },

    attention() {
      const { data, users } = read();
      const reductions = stagedChanges(data).filter(({ reduces }) => reduces);
      const expired = users.filter(
        ({ state, linkExpiresAt }) => state === "invited" && !!linkExpiresAt && new Date(linkExpiresAt) < new Date(),
      );
      return [
        ...reductions.map(({ view, subject }) => ({
          view,
          reason: `${subject} lost access before the host applied it.`,
        })),
        ...expired.map(({ name }) => ({ view: "Users", reason: `The sign-in link of ${name} has expired.` })),
      ];
    },
  };

  const api: AccessApi = {
    async users() {
      return read().users;
    },

    async sigils() {
      return read().sigils;
    },

    async items() {
      return sampleItems;
    },

    async reach() {
      return sampleReach;
    },

    async impact(edit) {
      return impactOf(edit);
    },

    async addUser({ id, ...rune }) {
      const { data, actor, ...access } = read();
      check(actor, refuseSignInName(id, access.users)?.message ?? refuseHolding(rune, {}, access, actor));
      saveUser(data, id, rune, actor.name);
      write(data);
    },

    async editSigils(userId, holding) {
      const { data, actor, ...access } = read();
      const user = access.users.find(({ id }) => id === userId)!;
      check(actor, refuseHolding(holding, user, access, actor));
      saveUser(data, userId, { name: user.name, note: user.note, ...holding }, actor.name);
      write(data);
    },

    async suspend(userId, remove) {
      const { data, users, actor } = read();
      const user = users.find(({ id }) => id === userId)!;
      check(actor, refuseSuspension(user, users, actor));

      const runs = impactOf({ user: userId, holding: NOTHING }).flatMap((impact) => impact.runs);
      const ended = { at: new Date().toISOString(), by: actor.name, devices: user.devices.length, runs };
      record(data, userId, "Suspended", actor.name);
      const { history, lastSeen } = data.sessions[userId]!;
      data.sessions[userId] = { history, lastSeen, ended, devices: [] };
      if (remove && waits(scenario)) {
        data.removals[userId] = pendingSince(scenario, actor.name);
      } else if (remove) {
        delete data.users.active[userId];
        delete data.sessions[userId];
      }
      write(data);
    },

    async restore(userId) {
      const { data, actor } = read();
      check(actor, undefined);
      restore(data, userId, actor.name);
      write(data);
    },

    async signOut(userId, deviceId) {
      const { data, actor } = read();
      check(actor, undefined);
      const session = data.sessions[userId]!;
      session.devices = session.devices.filter(({ id }, index) =>
        deviceId ? id !== deviceId : userId === signedIn && index === 0,
      );
      write(data);
    },

    async createSignInLink(userId) {
      const { data, users, actor } = read();
      check(actor, refuseLink(users.find(({ id }) => id === userId)!, actor));
      const expiresAt = new Date(Date.now() + DAY).toISOString();
      data.sessions[userId] = { devices: [], history: [], ...data.sessions[userId], linkExpiresAt: expiresAt };
      write(data);
      return { url: `${location.origin}/sign-in/${crypto.randomUUID()}`, expiresAt };
    },

    async saveSigil({ id, name, summary, access }) {
      const { data, sigils, actor } = read();
      const sigil = sigils.find((candidate) => candidate.id === id);
      check(actor, refuseSigilName({ id, name }, sigils)?.message ?? refuseAccess(access, sigil ?? {}, actor));
      const rune = { name, summary, custom: sigil?.custom ?? true, access };
      const isSame = (a: SigilRune, b: SigilRune): boolean =>
        a.name === b.name && a.summary === b.summary && sameAccess(a.access, b.access);
      saveEntry(scenario, data.sigils, id ?? runeName(name), rune, actor.name, isSame);
      write(data);
    },

    async removeSigil(sigilId) {
      const { data, sigils, actor } = read();
      const isCustom = sigils.some(({ id, custom }) => id === sigilId && custom);
      check(actor, isCustom ? undefined : "Only a custom Sigil can be removed.");
      saveEntry(scenario, data.sigils, sigilId, undefined, actor.name, () => false);
      if (!waits(scenario)) dropGrants(data, sigilId);
      write(data);
    },
  };

  return { user: read().actor, draft, api };
}
