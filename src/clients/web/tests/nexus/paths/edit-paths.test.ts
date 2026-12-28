/** What every edit in Paths has in common: saving, cancelling and trying again after a failure. */
import { screen, within } from "@testing-library/svelte";
import userEvent, { type UserEvent } from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { createMockApi } from "#mocks/index.ts";
import { scenarios } from "#mocks/scenarios.ts";
import { dialog, enterPath, findRow, inspector, openPaths, queryRow, selectRow } from "../../support/paths.ts";

interface PathEdit {
  edit: string;
  row: string;
  /** Opens the dialog and enters the change. */
  begin: (user: UserEvent) => Promise<void>;
  submit: string;
  /** What the row says once the change is staged. */
  saved: string;
  /** What the dialog still shows after a failed save. */
  kept: () => HTMLElement;
}

const edits: PathEdit[] = [
  {
    edit: "sharing a path",
    row: "Invoices",
    begin: (user) => enterPath(user, "~/Documents/Invoices/"),
    submit: "Stage change",
    saved: "Staged",
    kept: () => dialog().getByDisplayValue("~/Documents/Invoices/"),
  },
  {
    edit: "changing access",
    row: "Contracts",
    begin: async (user) => {
      await selectRow(user, "Contracts");
      await user.click(inspector().getByRole("button", { name: "Make read and write" }));
    },
    submit: "Stage change",
    saved: "Draft: Read and write",
    kept: () => dialog().getByText("Read and write"),
  },
  {
    edit: "stopping sharing",
    row: "Contracts",
    begin: async (user) => {
      await selectRow(user, "Contracts");
      await user.click(inspector().getByRole("button", { name: "Stop sharing" }));
    },
    submit: "Stage removal",
    saved: "Removal staged",
    kept: () => dialog().getByText("Not shared"),
  },
];

describe.each(edits)("$edit", ({ row, begin, submit, saved, kept }) => {
  /** Press the button once the dialog has checked the change. */
  async function press(user: UserEvent, name: string): Promise<void> {
    await expect.poll(() => dialog().getByRole<HTMLButtonElement>("button", { name }).disabled).toBe(false);
    await user.click(dialog().getByRole("button", { name }));
  }

  it("shows the saved change when the view is opened again", async () => {
    const user = userEvent.setup();
    const { unmount } = openPaths();
    await begin(user);
    await press(user, submit);
    expect(await within(await findRow(row)).findByText(saved)).toBeTruthy();
    expect(screen.queryByRole("dialog")).toBeNull();

    unmount();
    openPaths();

    expect(within(await findRow(row)).getByText(saved)).toBeTruthy();
  });

  it("keeps the original when it is cancelled", async () => {
    const user = userEvent.setup();
    const { unmount } = openPaths();
    await findRow("Contracts");
    const original = queryRow(row)?.textContent;
    await begin(user);

    await press(user, "Cancel");
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(queryRow(row)?.textContent).toBe(original);

    unmount();
    openPaths();
    await findRow("Contracts");
    expect(queryRow(row)?.textContent).toBe(original);
  });

  it("keeps the edit after a failed save, so it can be tried again", async () => {
    const user = userEvent.setup();
    openPaths(createMockApi(scenarios["save-fails"]));
    await begin(user);
    await press(user, submit);

    expect((await dialog().findByRole("alert")).textContent).toContain("nothing was saved");
    expect(kept()).toBeTruthy();

    await press(user, submit);
    expect(await within(await findRow(row)).findByText(saved)).toBeTruthy();
    expect(screen.queryByRole("dialog")).toBeNull();
  });
});

it("applies a change at once when the Codex is writable", async () => {
  const user = userEvent.setup();
  openPaths(createMockApi(scenarios.writable));
  await selectRow(user, "Contracts");
  await user.click(inspector().getByRole("button", { name: "Make read and write" }));

  await user.click(dialog().getByRole("button", { name: "Save" }));

  expect(await within(await findRow("Contracts")).findByText("Read and write")).toBeTruthy();
  expect(within(await findRow("Contracts")).getByText("Active")).toBeTruthy();
});

describe("while the Codex mode is unknown", () => {
  const noAnswer = () => Promise.reject(new Error("Vessel did not answer"));
  const saveButton = () => dialog().getByRole<HTMLButtonElement>("button", { name: "Save" });

  async function beginChange(user: UserEvent, name: string): Promise<void> {
    await selectRow(user, name);
    await user.click(inspector().getByRole("button", { name: /^Make read/ }));
  }

  it("blocks saving until the mode has loaded", async () => {
    const user = userEvent.setup();
    const api = createMockApi(scenarios.writable);
    api.codex.status = () => new Promise(() => {});
    openPaths(api);

    await beginChange(user, "Contracts");

    expect(saveButton().disabled).toBe(true);
    expect(dialog().queryByText(/this change is (staged|saved)/)).toBeNull();
  });

  it("offers a retry when the mode cannot be loaded", async () => {
    const user = userEvent.setup();
    const api = createMockApi(scenarios.writable);
    const { status } = api.codex;
    api.codex.status = noAnswer;
    openPaths(api);
    await beginChange(user, "Contracts");
    expect((await dialog().findByRole("alert")).textContent).toContain("cannot be saved yet");
    expect(saveButton().disabled).toBe(true);
    expect(dialog().queryByText(/this change is (staged|saved)/)).toBeNull();

    api.codex.status = status;
    await user.click(dialog().getByRole("button", { name: "Try again" }));

    expect(await dialog().findByText("The Codex is writable, so this change is saved.")).toBeTruthy();
    expect(saveButton().disabled).toBe(false);
  });

  it("does not rely on the last known mode when it cannot be loaded again", async () => {
    const user = userEvent.setup();
    const api = createMockApi();
    openPaths(api);
    await beginChange(user, "Projects");
    api.codex.status = noAnswer;
    await user.click(dialog().getByRole("button", { name: "Stage change" }));
    expect(await within(await findRow("Projects")).findByText("Draft: Read and write")).toBeTruthy();

    await beginChange(user, "site");

    expect(await dialog().findByRole("alert")).toBeTruthy();
    expect(saveButton().disabled).toBe(true);
  });
});

it("says which access remains through a shared parent", async () => {
  const user = userEvent.setup();
  openPaths();
  await selectRow(user, "site");

  await user.click(inspector().getByRole("button", { name: "Stop sharing" }));

  expect(dialog().getByText("Read only, through ~/Projects/")).toBeTruthy();
  expect(dialog().getByText(/remains reachable through it/)).toBeTruthy();
});
