/** Suspending, removing and restoring a user, signing out devices, and creating sign-in links. */
import { screen, within } from "@testing-library/svelte";
import userEvent, { type UserEvent } from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { createMockApi } from "#mocks/index.ts";
import { scenarios } from "#mocks/scenarios.ts";
import { openUsers } from "../../support/access.ts";
import { press, testEdits } from "../../support/edits.ts";
import { dialog, findRow, inspector, queryRow, selectRow, sidebar } from "../../support/nexus.ts";

async function openAction(user: UserEvent, name: string, action: string): Promise<void> {
  await selectRow(user, name);
  await user.click(inspector().getByRole("button", { name: action }));
}

const suspendNow = () => dialog().getByRole<HTMLButtonElement>("button", { name: "Suspend now" });
const alsoRemove = () => dialog().getByRole<HTMLInputElement>("checkbox", { name: /^Also remove Noor/ });

testEdits(openUsers, "Magus", [
  {
    edit: "suspending a user",
    row: "Noor",
    begin: (user) => openAction(user, "Noor", "Suspend"),
    submit: "Suspend now",
    saved: "Suspended",
    kept: () => dialog().getByText("Signs Noor out of 2 devices."),
  },
  {
    edit: "removing a user",
    row: "Noor",
    begin: async (user) => {
      await openAction(user, "Noor", "Suspend");
      await user.click(alsoRemove());
    },
    submit: "Suspend now",
    saved: "Removed",
    kept: () => {
      expect(alsoRemove().checked).toBe(true);
      return alsoRemove();
    },
  },
]);

it("shows how access ended and which work stopped", async () => {
  const user = userEvent.setup();
  openUsers();
  await openAction(user, "Noor", "Suspend");
  expect(await dialog().findByText("Stops Noor's Weekly digest at the next action.")).toBeTruthy();
  await press(user, "Suspend now");

  const ended = within((await inspector().findByText("Access ended")).closest("section")!);
  expect(ended.getByText(/by Magus$/)).toBeTruthy();
  expect(ended.getByText("2 devices")).toBeTruthy();
  const stopped = within(inspector().getByText("Work that stopped").closest("section")!);
  expect(stopped.getByText("Weekly digest").parentElement?.textContent).toContain("Stopped");
  expect(stopped.getByText("Draft reply").parentElement?.textContent).toContain("Cancelled");
  expect(inspector().queryByText("Can do")).toBeNull();
});

it("does not start the stopped work again when access returns", async () => {
  const user = userEvent.setup();
  const { access } = createMockApi();
  await access.suspend("noor", false);
  openUsers();

  await openAction(user, "Noor", "Restore access");
  expect(await within(await findRow("Noor")).findByText("Active")).toBeTruthy();

  await user.click(inspector().getByRole("button", { name: "Suspend" }));
  await expect.poll(() => suspendNow().disabled).toBe(false);
  expect(dialog().queryByText(/^Stops|^Cancels/)).toBeNull();
});

describe("restoring a removed user", () => {
  it("works from the Inspector", async () => {
    const user = userEvent.setup();
    await createMockApi().access.suspend("noor", true);
    openUsers();

    await openAction(user, "Noor", "Restore access");

    expect(await within(await findRow("Noor")).findByText("Active")).toBeTruthy();
    expect(sidebar().queryByRole("button", { name: "Review draft" })).toBeNull();
  });

  it("works by discarding the staged removal", async () => {
    const user = userEvent.setup();
    await createMockApi().access.suspend("noor", true);
    openUsers();
    await user.click(await screen.findByRole("button", { name: "Review draft" }));

    await user.click(dialog().getByRole("button", { name: "Discard and restore access" }));

    expect(await within(await findRow("Noor")).findByText("Active")).toBeTruthy();
  });

  it("brings an earlier staged edit back", async () => {
    const user = userEvent.setup();
    const { access } = createMockApi();
    await access.editSigils("ivo", { owner: false, grants: [{ sigil: "member" }, { sigil: "viewer" }] });
    await access.suspend("ivo", true);
    openUsers();

    await openAction(user, "Ivo", "Restore access");

    expect(await within(await findRow("Ivo")).findByText("Draft: Member, Viewer")).toBeTruthy();
  });

  it("can be tried again after a failure", async () => {
    const user = userEvent.setup();
    await createMockApi().access.suspend("noor", false);
    openUsers(createMockApi(scenarios["save-fails"]));

    await openAction(user, "Noor", "Restore access");
    expect((await inspector().findByRole("alert")).textContent).toContain("nothing was saved");

    await user.click(inspector().getByRole("button", { name: "Restore access" }));
    expect(await within(await findRow("Noor")).findByText("Active")).toBeTruthy();
    expect(inspector().queryByRole("alert")).toBeNull();
  });
});

it("removes a user for good when the Codex is writable", async () => {
  const user = userEvent.setup();
  openUsers(createMockApi(scenarios.writable));
  await openAction(user, "Noor", "Suspend");
  await user.click(alsoRemove());
  expect(dialog().getByText("Removes Noor for good. Only adding the user again gives access back.")).toBeTruthy();

  await press(user, "Suspend now");

  await expect.poll(() => queryRow("Noor")).toBeNull();
});

it.each([
  ["the last Owner", "Magus", scenarios.usual, "The last Owner who has signed in cannot be suspended or removed."],
  ["one's own account", "Ada", scenarios["as-manager"], "You cannot suspend yourself. Sign out a lost device instead."],
])("does not suspend %s", async (_, name, scenario, reason) => {
  const user = userEvent.setup();
  openUsers(createMockApi(scenario));

  await selectRow(user, name);

  expect(inspector().getByRole<HTMLButtonElement>("button", { name: "Suspend" }).disabled).toBe(true);
  expect(inspector().getByText(reason)).toBeTruthy();
});

it("keeps the focus in the panel when the used button disappears", async () => {
  const user = userEvent.setup();
  await createMockApi().access.suspend("noor", false);
  openUsers();

  await openAction(user, "Noor", "Restore access");

  expect(await inspector().findByRole("button", { name: "Suspend" })).toBeTruthy();
  expect(screen.getByRole("complementary").contains(document.activeElement)).toBe(true);
});

it("signs out one device and keeps the others", async () => {
  const user = userEvent.setup();
  openUsers();

  await openAction(user, "Noor", "Sign out Safari · iOS");

  await expect.poll(() => inspector().queryByText(/noor-phone/)).toBeNull();
  expect(inspector().getByText(/noor-mac/)).toBeTruthy();
  expect(within(await findRow("Noor")).getByText("Active")).toBeTruthy();
});

it("signs out every device except the one in use", async () => {
  const user = userEvent.setup();
  openUsers();

  await openAction(user, "Magus", "Sign out other devices");

  await expect.poll(() => inspector().queryByText("Firefox · Ubuntu")).toBeNull();
  expect(inspector().getByText("This device")).toBeTruthy();
  expect(inspector().queryByRole("button", { name: "Sign out other devices" })).toBeNull();
});

describe("a sign-in link", () => {
  it("is shown once", async () => {
    const user = userEvent.setup();
    openUsers();
    await openAction(user, "Ivo", "New sign-in link");
    await press(user, "Create link");
    const link = (await dialog().findByLabelText<HTMLInputElement>("Sign-in link")).value;
    expect(link).toContain("/sign-in/");

    await user.click(dialog().getByRole("button", { name: "Copy" }));
    expect(await navigator.clipboard.readText()).toBe(link);
    await press(user, "Done");

    await user.click(inspector().getByRole("button", { name: "New sign-in link" }));
    expect(dialog().queryByLabelText("Sign-in link")).toBeNull();
  });

  it("stays selectable when the browser does not allow copying", async () => {
    const user = userEvent.setup();
    openUsers();
    await openAction(user, "Ivo", "New sign-in link");
    await press(user, "Create link");
    vi.spyOn(navigator.clipboard, "writeText").mockRejectedValue(new Error());

    await user.click(await dialog().findByRole("button", { name: "Copy" }));

    expect(await dialog().findByText(/did not allow copying/)).toBeTruthy();
  });

  it("can be created again after a failure", async () => {
    const user = userEvent.setup();
    openUsers(createMockApi(scenarios["save-fails"]));
    await openAction(user, "Ivo", "New sign-in link");
    await press(user, "Create link");
    expect(await dialog().findByRole("alert")).toBeTruthy();

    await press(user, "Create link");

    expect(await dialog().findByLabelText("Sign-in link")).toBeTruthy();
  });

  it("for an Owner takes an Owner", async () => {
    const user = userEvent.setup();
    openUsers(createMockApi(scenarios["as-manager"]));

    await selectRow(user, "Magus");

    expect(inspector().getByRole<HTMLButtonElement>("button", { name: "New sign-in link" }).disabled).toBe(true);
    expect(inspector().getByText("Only an Owner can create a sign-in link for another Owner.")).toBeTruthy();
  });
});
