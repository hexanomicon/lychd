/** How access adds up, and what is in force while a draft waits. */
import { describe, expect, it } from "vitest";
import type { Access, Sigil, SignedInUser, User } from "#lib/api/access.ts";
import { isoDay } from "#lib/format.ts";
import { permissions } from "#lib/nexus/access/permissions.ts";
import {
  accessInForce,
  accessOf,
  compareHoldings,
  holdingInForce,
  mayGive,
  permissionsIn,
  refuseGrant,
  refusePermission,
  refuseSigilName,
  refuseSuspension,
  runeName,
  sameAccess,
  sameHolding,
  widest,
} from "#lib/nexus/access/rules.ts";
import { sampleSigils } from "#mocks/fixtures/access.ts";

const DAY = 86_400_000;
const today = isoDay(new Date());
const yesterday = isoDay(new Date(Date.now() - DAY));

const sigil = (id: string, active: Access): Sigil => ({
  id,
  name: id,
  summary: "",
  custom: true,
  active,
  heldBy: [],
});
const sigils = [
  sigil("runner", { "run-workflows": ["Release review"], "view-workflows": "all" }),
  sigil("editor", { "run-workflows": ["Update docs"], "edit-workflows": ["Update docs"] }),
];
const actor = (access: Access): SignedInUser => ({ id: "ada", name: "Ada", owner: false, access });
const holding = (...grants: { sigil: string; until?: string }[]) => ({ owner: false, grants });

describe("adding up access", () => {
  it("combines the named items of several Sigils", () => {
    expect(accessOf(holding({ sigil: "runner" }, { sigil: "editor" }), sigils)).toEqual({
      "run-workflows": ["Release review", "Update docs"],
      "view-workflows": "all",
      "edit-workflows": ["Update docs"],
    });
  });

  it("lets everything win over named items", () => {
    const access = widest([{ "run-workflows": ["Update docs"] }, { "run-workflows": "all" }]);
    expect(access["run-workflows"]).toBe("all");
  });

  it("counts a Sigil on its last day, and not after it", () => {
    expect(accessOf(holding({ sigil: "editor", until: today }), sigils)).toHaveProperty("edit-workflows");
    expect(accessOf(holding({ sigil: "editor", until: yesterday }), sigils)).toEqual({});
  });

  it("gives an Owner every permission", () => {
    expect(permissionsIn(accessOf({ owner: true, grants: [] }, sigils))).toHaveLength(18);
  });
});

describe("what is in force while a draft waits", () => {
  it("drops a removed Sigil and ignores a given one", () => {
    const active = holding({ sigil: "runner" });
    const draft = holding({ sigil: "editor" });
    expect(holdingInForce({ active, draft }).grants).toEqual([]);
  });

  it("follows the earlier of two end dates", () => {
    const active = holding({ sigil: "runner", until: today });
    expect(holdingInForce({ active, draft: holding({ sigil: "runner" }) }).grants[0]?.until).toBe(today);
    const shortened = holding({ sigil: "runner", until: yesterday });
    expect(holdingInForce({ active, draft: shortened }).grants[0]?.until).toBe(yesterday);
  });

  it("takes the Owner role away at once, and never gives it early", () => {
    const owner = { owner: true, grants: [] };
    expect(holdingInForce({ active: owner, draft: holding() }).owner).toBe(false);
    expect(holdingInForce({ active: holding(), draft: owner }).owner).toBe(false);
    expect(holdingInForce({ draft: owner }).owner).toBe(false);
  });

  it("keeps only the items that both versions of a Sigil allow", () => {
    const active: Access = { "run-workflows": "all", "edit-workflows": ["Update docs"], "use-bridge": "all" };
    const draft: Access = {
      "run-workflows": ["Update docs"],
      "edit-workflows": ["Release review"],
      "approve-steps": "all",
    };
    expect(accessInForce({ active, draft })).toEqual({ "run-workflows": ["Update docs"] });
  });
});

describe("comparing what a user holds", () => {
  it("counts a later end date as given and an earlier one as shortened", () => {
    const always = holding({ sigil: "runner" });
    const untilToday = holding({ sigil: "runner", until: today });
    expect(compareHoldings(untilToday, always).given.grants).toEqual([{ sigil: "runner" }]);
    expect(compareHoldings(always, untilToday).shortened).toEqual([{ sigil: "runner", until: today }]);
  });

  it("ignores the order of the Sigils", () => {
    expect(
      sameHolding(holding({ sigil: "runner" }, { sigil: "editor" }), holding({ sigil: "editor" }, { sigil: "runner" })),
    ).toBe(true);
  });
});

describe("who may give a Sigil", () => {
  it("compares named items", () => {
    const wanted: Access = { "run-workflows": ["Update docs"] };
    expect(mayGive(actor({ "run-workflows": "all" }), wanted)).toBe(true);
    expect(mayGive(actor({ "run-workflows": ["Update docs", "Release review"] }), wanted)).toBe(true);
    expect(mayGive(actor({ "run-workflows": ["Release review"] }), wanted)).toBe(false);
    expect(mayGive(actor({ "run-workflows": ["Update docs"] }), { "run-workflows": "all" })).toBe(false);
  });

  it("lets anyone keep or shorten a Sigil, but not extend one they could not give", () => {
    const active = holding({ sigil: "editor", until: today });
    const refuse = (until?: string) => refuseGrant({ sigil: "editor", until }, { active }, sigils, actor({}));
    expect(refuse(today)).toBeUndefined();
    expect(refuse()).toMatch(/you also hold/);
  });
});

describe("who may change a Sigil", () => {
  const active: Access = { "run-workflows": ["Update docs"] };
  const refuse = (scope: "all" | string[], holds: Access = {}) =>
    refusePermission("run-workflows", scope, { active }, actor(holds));

  it("lets anyone keep what the Sigil allows, but not widen it beyond what they hold", () => {
    expect(refuse(["Update docs"])).toBeUndefined();
    expect(refuse(["Update docs", "Release review"])).toMatch(/you also hold/);
    expect(refuse(["Update docs", "Release review"], { "run-workflows": ["Release review"] })).toBeUndefined();
    expect(refuse("all", { "run-workflows": ["Release review"] })).toMatch(/you also hold/);
  });

  it("refuses a permission that covers nothing", () => {
    expect(refuse([])).toMatch(/at least one item/);
  });

  it("compares accesses by their items, in any order", () => {
    expect(sameAccess({ "run-workflows": ["a", "b"] }, { "run-workflows": ["b", "a"] })).toBe(true);
    expect(sameAccess({ "run-workflows": ["a"] }, { "run-workflows": "all" })).toBe(false);
  });
});

describe("the name of a Sigil", () => {
  const renamed = [{ ...sigil("editor", {}), name: "Editor", draftText: { name: "Writer" } }];

  it("is unique, whatever its case, and counts the name in the draft", () => {
    expect(refuseSigilName({ name: "EDITOR" }, renamed)?.existing?.id).toBe("editor");
    expect(refuseSigilName({ name: "writer" }, renamed)?.existing?.id).toBe("editor");
    expect(refuseSigilName({ id: "editor", name: "Writer" }, renamed)).toBeUndefined();
  });

  it("can name a Rune", () => {
    expect(refuseSigilName({ name: "李" }, [])?.message).toMatch(/at least one letter/);
  });
});

describe("who may be suspended", () => {
  const user = (id: string, owner: boolean, rest: Partial<User> = {}): User => ({
    id,
    name: id,
    active: { owner, grants: [] },
    state: "active",
    devices: [],
    history: [],
    ...rest,
  });
  const lin = user("lin", true);

  it("lets one of two Owners go", () => {
    expect(refuseSuspension(lin, [lin, user("noor", true)], actor({}))).toBeUndefined();
  });

  it.each(["suspended", "invited"] as const)("protects the last Owner, without counting one who is %s", (state) => {
    const other = user("ivo", true, { state });
    expect(refuseSuspension(lin, [lin, other], actor({}))).toMatch(/last Owner/);
    expect(refuseSuspension(other, [lin, other], actor({}))).toBeUndefined();
  });

  it("protects the account of the acting user", () => {
    expect(refuseSuspension(user("ada", false), [], actor({}))).toMatch(/yourself/);
  });
});

it.each([
  ["Zoë Martin", "zoe-martin"],
  ["  O'Neil, Sam  ", "o-neil-sam"],
  ["李", ""],
])("suggests a sign-in name for %s", (name, expected) => {
  expect(runeName(name)).toBe(expected);
});

// The table in docs/altar/nexus/access/sigils.md.
it("starts the default Sigils with the documented permissions", () => {
  const count = (id: keyof typeof sampleSigils): number => permissionsIn(sampleSigils[id].access).length;

  expect(permissions).toHaveLength(18);
  expect([count("operator"), count("member"), count("viewer")]).toEqual([11, 5, 4]);
});
