/** What every edit in Paths has in common: saving, cancelling and trying again after a failure. */
import { fireEvent, screen, within } from "@testing-library/svelte";
import userEvent, { type UserEvent } from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import type { PathsSnapshot, ShareRequest } from "#lib/api/paths.ts";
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

describe("while a change is being saved", () => {
  const button = (name: string) => dialog().getByRole<HTMLButtonElement>("button", { name });

  /** Stage an access change that Vessel answers only once `answer` is called, with an error to refuse it. */
  async function beginSlowSave(user: UserEvent) {
    const api = createMockApi();
    const { share } = api.paths;
    const { promise, resolve } = Promise.withResolvers<Error | undefined>();
    const slowShare = vi.fn(async (request: ShareRequest) => {
      const error = await promise;
      if (error) throw error;
      await share(request);
    });
    api.paths.share = slowShare;
    const { unmount } = openPaths(api);
    await selectRow(user, "Projects");
    await user.click(inspector().getByRole("button", { name: "Make read and write" }));
    await user.click(button("Stage change"));
    return { api, slowShare, answer: resolve, unmount };
  }

  it("cannot be closed until the change is saved", async () => {
    const user = userEvent.setup();
    const { answer } = await beginSlowSave(user);

    expect(button("Cancel").disabled).toBe(true);
    expect(button("Close").disabled).toBe(true);
    // Escape makes the browser send this event first, and closes the dialog unless it is prevented.
    const closes = await fireEvent(screen.getByRole("dialog"), new Event("cancel", { cancelable: true }));
    expect(closes).toBe(false);

    answer(undefined);
    expect(await within(await findRow("Projects")).findByText("Draft: Read and write")).toBeTruthy();
    expect(screen.queryByRole("dialog")).toBeNull();
  });

  it("is saved only once when the button is pressed again", async () => {
    const user = userEvent.setup();
    const { slowShare, answer } = await beginSlowSave(user);

    await user.click(button("Saving…"));
    answer(undefined);

    expect(await within(await findRow("Projects")).findByText("Draft: Read and write")).toBeTruthy();
    expect(slowShare).toHaveBeenCalledTimes(1);
  });

  it("can be cancelled again once the save has failed", async () => {
    const user = userEvent.setup();
    const { answer } = await beginSlowSave(user);

    answer(new Error("Vessel refused the change."));
    expect((await dialog().findByRole("alert")).textContent).toContain("Vessel refused the change.");
    await user.click(button("Cancel"));

    expect(screen.queryByRole("dialog")).toBeNull();
    expect(within(await findRow("Projects")).getByText("Active")).toBeTruthy();
  });

  it("finishes without an error after the view is left", async () => {
    const user = userEvent.setup();
    const { api, answer, unmount } = await beginSlowSave(user);

    unmount();
    answer(undefined);

    // Vitest fails the run when closing the removed dialog throws.
    await expect.poll(async () => (await api.codex.status()).staged).toHaveLength(1);
  });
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

it("warns that the list is old when it cannot be loaded again after a save", async () => {
  const user = userEvent.setup();
  const api = createMockApi();
  const { list } = api.paths;
  openPaths(api);
  await selectRow(user, "Projects");
  await user.click(inspector().getByRole("button", { name: "Make read and write" }));
  api.paths.list = () => Promise.reject(new Error("Vessel did not answer"));
  await user.click(dialog().getByRole("button", { name: "Stage change" }));

  const main = within(screen.getByRole("main"));
  expect((await main.findByRole("alert")).textContent).toContain("may be out of date");
  expect(within(await findRow("Projects")).getByText("Active")).toBeTruthy();
  // In a narrow window the Inspector covers the list, so it carries the warning too.
  expect(inspector().getByRole("alert").textContent).toContain("may be out of date");

  api.paths.list = list;
  await user.click(main.getByRole("button", { name: "Try again" }));

  expect(await within(await findRow("Projects")).findByText("Draft: Read and write")).toBeTruthy();
  expect(screen.queryByRole("alert")).toBeNull();
});

it.each([
  ["an old list", (late: PromiseWithResolvers<PathsSnapshot>, old: PathsSnapshot) => late.resolve(old)],
  ["a failure", (late: PromiseWithResolvers<PathsSnapshot>) => late.reject(new Error("Vessel did not answer"))],
])("ignores %s that arrives after a newer list", async (_, answer) => {
  const user = userEvent.setup();
  const api = createMockApi();
  const { list } = api.paths;
  const old = await list();
  const late = Promise.withResolvers<PathsSnapshot>();
  openPaths(api);
  const change = async (name: string): Promise<void> => {
    await selectRow(user, name);
    await user.click(inspector().getByRole("button", { name: /^Make read/ }));
    await user.click(dialog().getByRole("button", { name: "Stage change" }));
  };

  await findRow("Projects");
  api.paths.list = () => late.promise;
  await change("Projects");
  api.paths.list = list;
  await change("site");
  expect(await within(await findRow("Projects")).findByText("Draft: Read and write")).toBeTruthy();

  answer(late, old);
  // Nothing should change, so wait long enough for a wrong update to show.
  await new Promise((resolve) => setTimeout(resolve, 20));
  expect(within(await findRow("Projects")).getByText("Draft: Read and write")).toBeTruthy();
  expect(screen.queryByRole("alert")).toBeNull();
});

describe("the focus stays in the side panel", () => {
  const focusIsInPanel = () => screen.getByRole("complementary").contains(document.activeElement);

  it("after a change is saved from the Inspector", async () => {
    const user = userEvent.setup();
    openPaths();
    await selectRow(user, "Projects");
    await user.click(inspector().getByRole("button", { name: "Make read and write" }));

    await user.click(dialog().getByRole("button", { name: "Stage change" }));

    expect(await inspector().findByRole("button", { name: "Discard this change" })).toBeTruthy();
    expect(focusIsInPanel()).toBe(true);
  });

  it("after a new path is discarded and leaves the list", async () => {
    const user = userEvent.setup();
    const api = createMockApi();
    await api.paths.share({ path: "~/Music/", access: "read-only" });
    openPaths(api);
    await selectRow(user, "Music");

    await user.click(inspector().getByRole("button", { name: "Discard this change" }));

    expect(await inspector().findByText(/Select a path/)).toBeTruthy();
    expect(focusIsInPanel()).toBe(true);
  });

  it("unless the user has moved it elsewhere", async () => {
    const user = userEvent.setup();
    const api = createMockApi();
    await api.paths.share({ path: "~/Music/", access: "read-only" });
    const { discard } = api.codex;
    const { promise, resolve } = Promise.withResolvers<void>();
    api.codex.discard = async (id) => {
      await promise;
      await discard(id);
    };
    openPaths(api);
    await selectRow(user, "Music");
    await user.click(inspector().getByRole("button", { name: "Discard this change" }));
    const share = screen.getByRole("button", { name: "Share path" });
    share.focus();

    resolve();

    expect(await inspector().findByText(/Select a path/)).toBeTruthy();
    expect(document.activeElement).toBe(share);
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
