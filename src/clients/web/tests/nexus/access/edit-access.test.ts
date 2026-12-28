/** Adding a user, and giving or taking away Sigils. */
import { screen, within } from "@testing-library/svelte";
import userEvent from "@testing-library/user-event";
import { expect, it } from "vitest";
import { isoDay } from "#lib/format.ts";
import { createMockApi } from "#mocks/index.ts";
import { scenarios } from "#mocks/scenarios.ts";
import { enterName, openSigils, openUsers, sigilBox, toggleSigils, withAccess } from "../../support/access.ts";
import { type EditCase, press, testEdits } from "../../support/edits.ts";
import { dialog, findRow, inspector, queryRow, selectRow, sidebar } from "../../support/nexus.ts";

const edits: EditCase[] = [
  {
    edit: "adding a user",
    row: "Ravi",
    begin: async (user) => {
      await enterName(user, "Ravi");
      await user.click(sigilBox("Member"));
    },
    submit: "Stage change",
    saved: "Staged",
    kept: () => dialog().getByDisplayValue("Ravi"),
  },
  {
    edit: "giving a Sigil",
    row: "Ivo",
    begin: (user) => toggleSigils(user, "Ivo", ["Operator"]),
    submit: "Stage change",
    saved: "Draft: Member, Docs editor, Operator",
    kept: () => dialog().getByText("Ivo gets Operator."),
  },
  {
    edit: "taking a Sigil away",
    row: "Ivo",
    begin: (user) => toggleSigils(user, "Ivo", ["Docs editor"]),
    submit: "Save",
    saved: "Staged",
    kept: () => dialog().getByText("Ivo loses Docs editor."),
  },
];

testEdits(openUsers, "Magus", edits);

it("ends removed access at once, while added access waits in the draft", async () => {
  const user = userEvent.setup();
  openUsers();
  await toggleSigils(user, "Ivo", ["Docs editor", "Viewer"]);
  const now = within(dialog().getByRole("region", { name: "Takes effect now" }));
  const later = within(dialog().getByRole("region", { name: "Once the operator applies the draft on the host" }));
  expect(now.getByText("Ivo can no longer edit workflows (Update docs).")).toBeTruthy();
  expect(later.getByText("Ivo gets Viewer.")).toBeTruthy();

  await press(user, "Save");

  expect(await within(await findRow("Ivo")).findByText("Draft: Member, Viewer")).toBeTruthy();
  expect(within(await findRow("Ivo")).queryByText("Docs editor")).toBeNull();
  await user.click(inspector().getByText("Loom"));
  expect(inspector().getByText("Run workflows")).toBeTruthy();
  expect(inspector().queryByText("Edit workflows")).toBeNull();
  expect(inspector().queryByText("Orb")).toBeNull();
});

it("gives removed access back when the change is discarded", async () => {
  const user = userEvent.setup();
  openUsers();
  await toggleSigils(user, "Ivo", ["Docs editor"]);
  await press(user, "Save");

  await user.click(await inspector().findByRole("button", { name: "Discard and restore access" }));

  expect(await within(await findRow("Ivo")).findByText("Docs editor")).toBeTruthy();
  expect(within(await findRow("Ivo")).queryByText("Staged")).toBeNull();
  expect(sidebar().queryByRole("button", { name: "Review draft" })).toBeNull();
});

it("names the runs and workflows that stop before access ends", async () => {
  const user = userEvent.setup();
  openUsers();

  await toggleSigils(user, "Noor", ["Member"]);
  expect(await dialog().findByText("Stops Noor's Weekly digest at the next action.")).toBeTruthy();
  expect(dialog().getByText("Cancels Noor's Draft reply (queued) and Expense check (waiting for approval).")).toBeTruthy();
  await press(user, "Cancel");

  await toggleSigils(user, "Ada", ["Operator"]);
  expect(await dialog().findByText("Loom marks Release review as unavailable for Ada.")).toBeTruthy();
});

it("waits for the runs that stop, but not when Vessel cannot name them", async () => {
  const user = userEvent.setup();
  let fail = (): void => {};
  const answer = new Promise<never>((_, reject) => {
    fail = () => reject(new Error());
  });
  openUsers(withAccess({ impact: () => answer }));
  await toggleSigils(user, "Noor", ["Member"]);
  expect(dialog().getByRole<HTMLButtonElement>("button", { name: "Save" }).disabled).toBe(true);

  fail();

  expect(await dialog().findByText("Vessel could not say which runs this stops.")).toBeTruthy();
  await press(user, "Save");
  expect(await within(await findRow("Noor")).findByText("None")).toBeTruthy();
});

it("ends a Sigil earlier at once", async () => {
  const user = userEvent.setup();
  openUsers();
  await toggleSigils(user, "Ivo", []);

  await user.type(dialog().getByLabelText("Member until"), isoDay(new Date()));
  expect(dialog().getByText(/^Member ends after/)).toBeTruthy();
  await press(user, "Save");

  expect(await within(await findRow("Ivo")).findByText(/^Member until/)).toBeTruthy();
});

it("applies an addition at once when the Codex is writable", async () => {
  const user = userEvent.setup();
  openUsers(createMockApi(scenarios.writable));

  await enterName(user, "Ravi");
  await press(user, "Save");

  expect((await findRow("Ravi")).textContent).toMatch(/None.*Invited.*No link yet/s);
});

it("stops nothing when a writable Codex replaces a Sigil with a wider one", async () => {
  const user = userEvent.setup();
  openUsers(createMockApi(scenarios.writable));

  await toggleSigils(user, "Noor", ["Member", "Operator"]);

  await expect.poll(() => dialog().getByRole<HTMLButtonElement>("button", { name: "Save" }).disabled).toBe(false);
  expect(dialog().getByText("Noor gets Operator.")).toBeTruthy();
  expect(dialog().queryByText(/can no longer|Stops|Cancels/)).toBeNull();
});

it("marks a staged holder in Sigils", async () => {
  await createMockApi().access.addUser({ id: "ravi", name: "Ravi", owner: false, grants: [{ sigil: "member" }] });
  openSigils();

  expect((await findRow("Member")).textContent).toContain("Noor, Ivo, Ravi (staged)");
});

it("suggests a sign-in name until another one is typed", async () => {
  const user = userEvent.setup();
  openUsers();
  await enterName(user, "Zoë Martin");
  const signInName = dialog().getByLabelText<HTMLInputElement>("Sign-in name");
  expect(signInName.value).toBe("zoe-martin");

  await user.clear(signInName);
  await user.type(signInName, "zoe");
  await user.type(dialog().getByLabelText("Name"), "ez");

  expect(signInName.value).toBe("zoe");
});

it("says that a user without a Sigil sees only Settings", async () => {
  const user = userEvent.setup();
  openUsers();

  await enterName(user, "Ravi");

  expect(dialog().getByText("Ravi sees only Settings.")).toBeTruthy();
});

it("refuses a sign-in name in the wrong form", async () => {
  const user = userEvent.setup();
  openUsers();
  await enterName(user, "Ravi");

  await user.type(dialog().getByLabelText("Sign-in name"), "_K");

  expect(dialog().getByRole("alert").textContent).toContain("lowercase letters, digits and single hyphens");
  expect(dialog().getByRole<HTMLButtonElement>("button", { name: "Stage change" }).disabled).toBe(true);
});

it("leads to the user who already has a sign-in name", async () => {
  const user = userEvent.setup();
  openUsers();
  await enterName(user, "Ivo");
  expect(dialog().getByRole("alert").textContent).toContain("Sign-in names are unique");

  await user.click(dialog().getByRole("button", { name: "Show Ivo in the list" }));

  expect(screen.queryByRole("dialog")).toBeNull();
  expect(inspector().getByRole("heading", { name: "Ivo" })).toBeTruthy();
});

it("refuses an end date in the past", async () => {
  const user = userEvent.setup();
  openUsers();
  await toggleSigils(user, "Lin", ["Member"]);

  await user.type(dialog().getByLabelText("Member until"), "2020-01-31");

  expect(dialog().getByRole("alert").textContent).toContain("would end before it starts");
  expect(dialog().getByRole<HTMLButtonElement>("button", { name: "Stage change" }).disabled).toBe(true);
});

it("lets a manager give only what the manager also holds", async () => {
  const user = userEvent.setup();
  openUsers(createMockApi(scenarios["as-manager"]));
  await toggleSigils(user, "Lin", []);

  expect(sigilBox("Operator").disabled).toBe(false);
  expect(sigilBox("Docs editor").disabled).toBe(true);
  expect(dialog().getByText("Only a Sigil whose permissions you also hold can be given.")).toBeTruthy();
  expect(sigilBox("Owner").disabled).toBe(true);
  expect(dialog().getByText("Only an Owner can make another Owner.")).toBeTruthy();
});

it("keeps the role of the last Owner", async () => {
  const user = userEvent.setup();
  openUsers();
  await toggleSigils(user, "Magus", []);

  expect(sigilBox("Owner").checked).toBe(true);
  expect(sigilBox("Owner").disabled).toBe(true);
  expect(dialog().getByText("The last Owner who has signed in keeps the role.")).toBeTruthy();
});

it("does not leave the instance to an Owner who has never signed in", async () => {
  const user = userEvent.setup();
  const api = createMockApi(scenarios.writable);
  await api.access.editSigils("ivo", { owner: true, grants: [] });
  openUsers(api);
  expect((await findRow("Ivo")).textContent).toMatch(/Owner.*Invited/s);

  await toggleSigils(user, "Magus", []);

  expect(sigilBox("Owner").disabled).toBe(true);
  await expect(api.access.editSigils("magus", { owner: false, grants: [] })).rejects.toThrow("last Owner");
});

it("takes a discarded new user out of the list", async () => {
  const user = userEvent.setup();
  await createMockApi().access.addUser({ id: "ravi", name: "Ravi", owner: false, grants: [] });
  openUsers();
  await selectRow(user, "Ravi");

  await user.click(inspector().getByRole("button", { name: "Discard this change" }));

  await expect.poll(() => queryRow("Ravi")).toBeNull();
});
