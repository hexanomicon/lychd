/** Creating, copying, editing and removing Sigils. */
import { screen, within } from "@testing-library/svelte";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { createMockApi } from "#mocks/index.ts";
import { scenarios } from "#mocks/scenarios.ts";
import { openSigilDialog, openSigils, openUsers, permissionBox, togglePermissions } from "../../support/access.ts";
import { press, testEdits } from "../../support/edits.ts";
import { dialog, findRow, inspector, queryRow, selectRow } from "../../support/nexus.ts";

const submitButton = (name: string) => dialog().getByRole<HTMLButtonElement>("button", { name });

testEdits(openSigils, "Operator", [
  {
    edit: "creating a Sigil",
    row: "Release approver",
    begin: async (user) => {
      await user.click(await screen.findByRole("button", { name: "New Sigil" }));
      await user.type(dialog().getByLabelText("Name"), "Release approver");
      await togglePermissions(user, ["Approve steps"]);
    },
    submit: "Stage change",
    saved: "Staged",
    kept: () => dialog().getByDisplayValue("Release approver"),
  },
  {
    edit: "taking a permission away",
    row: "Member",
    begin: async (user) => {
      await openSigilDialog(user, "Member", "Edit");
      await togglePermissions(user, ["Use applications"]);
    },
    submit: "Save",
    saved: "4",
    kept: () => dialog().getByText("This Sigil no longer lets Noor and Ivo use applications."),
  },
  {
    edit: "removing a Sigil",
    row: "Docs editor",
    begin: (user) => openSigilDialog(user, "Docs editor", "Remove"),
    submit: "Remove Sigil",
    saved: "Removed",
    kept: () => dialog().getByText("Held by: Ivo."),
  },
]);

it("removes a permission at once and stages an added one in the same save", async () => {
  const user = userEvent.setup();
  const { unmount } = openSigils();
  await openSigilDialog(user, "Docs editor", "Edit");
  await togglePermissions(user, ["Approve steps", "Use applications"]);
  await user.selectOptions(dialog().getByLabelText("Approve steps covers"), "Only named workflows");
  expect(submitButton("Save").disabled).toBe(true);
  expect(dialog().getByText("Choose at least one item.")).toBeTruthy();
  const items = within(dialog().getByRole("group", { name: "Approve steps: workflows" }));
  await user.click(items.getByRole("checkbox", { name: "Update docs" }));

  const row = (label: string) => permissionBox(label).closest(".row")!.textContent;
  expect(row("Approve steps")).toContain("Added");
  expect(row("Use applications")).toContain("Removed");
  const now = within(dialog().getByRole("region", { name: "Takes effect now" }));
  const later = within(dialog().getByRole("region", { name: "Once the operator applies the draft on the host" }));
  expect(now.getByText("This Sigil no longer lets Ivo use applications.")).toBeTruthy();
  expect(later.getByText("This Sigil lets Ivo approve steps (Update docs).")).toBeTruthy();
  await press(user, "Save");

  expect(await within(await findRow("Docs editor")).findByText("Draft: 6")).toBeTruthy();
  expect(inspector().queryByText("Applications")).toBeNull();
  expect(inspector().getByText("6 permissions, with approve steps (Update docs), without use applications")).toBeTruthy();

  unmount();
  openUsers();
  await selectRow(user, "Ivo");
  await user.click(inspector().getByText("Loom"));
  expect(inspector().queryByText(/^Approve steps/)).toBeNull();
});

it("gives a removed permission back when the change is discarded", async () => {
  const user = userEvent.setup();
  openSigils();
  await openSigilDialog(user, "Member", "Edit");
  await togglePermissions(user, ["Use applications"]);
  await press(user, "Save");

  await user.click(await inspector().findByRole("button", { name: "Discard and restore access" }));

  expect(await within(await findRow("Member")).findByText("5")).toBeTruthy();
});

it("removes a custom Sigil while an edit of it is staged", async () => {
  const user = userEvent.setup();
  openSigils();
  await openSigilDialog(user, "Docs editor", "Edit");
  await togglePermissions(user, ["Use applications"]);
  await press(user, "Save");
  expect(await inspector().findByRole("button", { name: "Discard and restore access" })).toBeTruthy();

  await user.click(inspector().getByRole("button", { name: "Remove" }));
  await press(user, "Remove Sigil");

  expect(await within(await findRow("Docs editor")).findByText("Removed")).toBeTruthy();
});

it("starts a copy with the permissions of the Sigil, and without its name", async () => {
  const user = userEvent.setup();
  openSigils();
  await openSigilDialog(user, "Docs editor", "Copy");
  expect(dialog().getByLabelText<HTMLInputElement>("Name").value).toBe("");
  expect(permissionBox("Edit workflows").checked).toBe(true);

  await user.type(dialog().getByLabelText("Name"), "Docs reader");
  await togglePermissions(user, ["Edit workflows"]);
  await press(user, "Stage change");

  expect((await findRow("Docs reader")).textContent).toMatch(/5.*Nobody yet.*Staged/s);
  expect((await findRow("Docs editor")).textContent).toMatch(/6.*Ivo.*Active/s);
});

it("fills a new Sigil from another one", async () => {
  const user = userEvent.setup();
  openSigils();
  await user.click(await screen.findByRole("button", { name: "New Sigil" }));

  await user.selectOptions(dialog().getByLabelText("Start from"), "Viewer");
  expect(permissionBox("View all runs").checked).toBe(true);

  await user.selectOptions(dialog().getByLabelText("Start from"), "Nothing");
  expect(permissionBox("View all runs").checked).toBe(false);
});

it("edits a default Sigil, but does not remove it", async () => {
  const user = userEvent.setup();
  openSigils();

  await selectRow(user, "Viewer");

  expect(inspector().getByRole("button", { name: "Edit" })).toBeTruthy();
  expect(inspector().queryByRole("button", { name: "Remove" })).toBeNull();
});

it("takes a removed Sigil away from its holders when the Codex is writable", async () => {
  const user = userEvent.setup();
  const api = createMockApi(scenarios.writable);
  const { unmount } = openSigils(api);
  await openSigilDialog(user, "Docs editor", "Remove");
  await press(user, "Remove Sigil");
  await expect.poll(() => queryRow("Docs editor")).toBeNull();

  unmount();
  openUsers(api);

  expect((await findRow("Ivo")).textContent).toContain("Member");
  expect((await findRow("Ivo")).textContent).not.toMatch(/docs.editor/i);
});

describe("Nexus refuses", () => {
  it("a name that is already used, and leads to the Sigil that has it", async () => {
    const user = userEvent.setup();
    openSigils();
    await user.click(await screen.findByRole("button", { name: "New Sigil" }));
    await user.type(dialog().getByLabelText("Name"), "member");
    expect(dialog().getByText(/Sigil names are unique/)).toBeTruthy();
    expect(submitButton("Stage change").disabled).toBe(true);

    await user.click(dialog().getByRole("button", { name: "Show Member in the list" }));

    expect(screen.queryByRole("dialog")).toBeNull();
    expect(inspector().getByRole("heading", { name: "Member" })).toBeTruthy();
  });

  it("a Sigil without a permission", async () => {
    const user = userEvent.setup();
    openSigils();
    await user.click(await screen.findByRole("button", { name: "New Sigil" }));

    await user.type(dialog().getByLabelText("Name"), "Guest");

    expect(dialog().getByText("A Sigil needs at least one permission.")).toBeTruthy();
    expect(submitButton("Stage change").disabled).toBe(true);
  });

  it("a permission that the acting user does not hold", async () => {
    const user = userEvent.setup();
    openSigils(createMockApi(scenarios["as-manager"]));

    await openSigilDialog(user, "Member", "Edit");

    expect(permissionBox("Approve steps").disabled).toBe(false);
    expect(permissionBox("Force switch").disabled).toBe(true);
    expect(permissionBox("Force switch").closest(".row")!.textContent).toContain(
      "Only permissions you also hold can be added.",
    );
  });
});

it("offers no actions to a viewer", async () => {
  const user = userEvent.setup();
  openSigils(createMockApi(scenarios["as-viewer"]));

  await selectRow(user, "Docs editor");

  expect(screen.queryByRole("button", { name: "New Sigil" })).toBeNull();
  for (const name of ["Edit", "Copy", "Remove"]) expect(inspector().queryByRole("button", { name })).toBeNull();
});
