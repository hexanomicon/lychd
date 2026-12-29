/** Choosing a path to share, and the paths that are refused. */
import { screen, within } from "@testing-library/svelte";
import userEvent, { type UserEvent } from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { createMockApi } from "#mocks/index.ts";
import { scenarios } from "#mocks/scenarios.ts";
import { dialog, findRow, inspector, selectRow } from "../../support/nexus.ts";
import { enterPath, openPaths } from "../../support/paths.ts";

const submitButton = () => dialog().getByRole<HTMLButtonElement>("button", { name: "Stage change" });

it.each([
  ["is relative", "Documents/", /Use an absolute path/],
  ["is the whole disk", "/", /would remove the boundary/],
  ["does not exist", "~/Nowhere/", /Nothing exists at this path/],
  ["is closed by LychD", "~/.local/share/lychd/postgres/data/", /keeps this path closed/],
  ["is set by LychD", "~/models/", /LychD sets the access/],
  ["is already shared the same way", "~/Projects/", /Nothing would change/],
])("refuses a path that %s", async (_, path, reason) => {
  const user = userEvent.setup();
  openPaths();

  await enterPath(user, path);

  expect((await dialog().findByRole("alert")).textContent).toMatch(reason);
  expect(submitButton().disabled).toBe(true);
});

it("refuses to make the settings writable", async () => {
  const user = userEvent.setup();
  openPaths();
  await enterPath(user, "~/.config/lychd/lychd.toml");

  await user.click(dialog().getByRole("radio", { name: /Read and write/ }));

  expect((await dialog().findByRole("alert")).textContent).toMatch(/settings stay read-only/);
});

it("refuses a relative path inside containers", async () => {
  const user = userEvent.setup();
  openPaths();
  await enterPath(user, "~/Music/");

  await user.type(dialog().getByLabelText("Mount as"), "music");

  expect((await dialog().findByRole("alert")).textContent).toMatch(/Mount as needs an absolute path/);
});

it("refuses a path inside containers that another path uses", async () => {
  const user = userEvent.setup();
  openPaths();
  await enterPath(user, "~/Music/");

  await user.type(dialog().getByLabelText("Mount as"), "/models");

  expect((await dialog().findByRole("alert")).textContent).toMatch(/~\/models\/ is already mounted at \/models/);
  expect(submitButton().disabled).toBe(true);
});

it("leads to the row of a path that is already shared", async () => {
  const user = userEvent.setup();
  openPaths();
  await enterPath(user, "~/Projects");

  await user.click(await dialog().findByRole("button", { name: "Show Projects in the list" }));

  expect(screen.queryByRole("dialog")).toBeNull();
  expect(inspector().getByRole("heading", { name: "Projects" })).toBeTruthy();
});

it("shares a path that was picked while browsing", async () => {
  const user = userEvent.setup();
  openPaths();
  await user.click(await screen.findByRole("button", { name: "Share path" }));
  await user.click(await dialog().findByRole("button", { name: "Open Documents" }));

  await user.click(await dialog().findByRole("button", { name: "Receipts" }));

  expect(dialog().getByLabelText<HTMLInputElement>("Path").value).toBe("~/Documents/Receipts/");
  expect(await dialog().findByText(/can read files in this folder/)).toBeTruthy();
  await user.click(submitButton());
  expect(await findRow("Receipts")).toBeTruthy();
});

it("lists hidden entries only on request, and marks what LychD keeps", async () => {
  const user = userEvent.setup();
  openPaths();
  await user.click(await screen.findByRole("button", { name: "Share path" }));
  const models = await dialog().findByRole<HTMLButtonElement>("button", { name: /^models Built in/ });
  expect(models.disabled).toBe(true);
  expect(dialog().queryByRole("button", { name: ".config" })).toBeNull();

  await user.click(dialog().getByRole("checkbox", { name: "Show hidden" }));

  expect(await dialog().findByRole("button", { name: ".config" })).toBeTruthy();
});

it("keeps the path inside containers with the change", async () => {
  const user = userEvent.setup();
  openPaths();
  await enterPath(user, "~/Music/");
  await user.type(dialog().getByLabelText("Mount as"), "/music");
  expect(await dialog().findByText("Containers see it at /music.")).toBeTruthy();

  await user.click(submitButton());
  await user.click(within(await findRow("Music")).getByRole("button"));

  expect(inspector().getByText("Read only, mounted at /music")).toBeTruthy();
});

describe("when the path already has a Mount as", () => {
  const mountAs = () => dialog().getByLabelText<HTMLInputElement>("Mount as");

  /** Open the dialog with Music shared read-only at /music and Receipts at /receipts. */
  async function openWithMounts(user: UserEvent, path: string): Promise<void> {
    const api = createMockApi();
    await api.paths.share({ path: "~/Music/", access: "read-only", mountPath: "/music" });
    await api.paths.share({ path: "~/Documents/Receipts/", access: "read-only", mountPath: "/receipts" });
    openPaths(api);
    await enterPath(user, path);
  }

  async function changePath(user: UserEvent, path: string): Promise<void> {
    await user.clear(dialog().getByLabelText("Path"));
    await user.click(dialog().getByLabelText("Path"));
    await user.paste(path);
  }

  it("keeps it when only the access changes", async () => {
    const user = userEvent.setup();
    await openWithMounts(user, "~/Music");
    expect(mountAs().value).toBe("/music");

    await user.click(dialog().getByRole("radio", { name: /Read and write/ }));
    await expect.poll(() => submitButton().disabled).toBe(false);
    await user.click(submitButton());

    await selectRow(user, "Music");
    expect(await inspector().findByText("Read and write, mounted at /music")).toBeTruthy();
  });

  it("removes it only when the field is emptied, and says so", async () => {
    const user = userEvent.setup();
    await openWithMounts(user, "~/Music/");

    await user.clear(mountAs());
    expect(await dialog().findByText("Containers no longer see it at /music.")).toBeTruthy();
    await user.click(submitButton());

    await selectRow(user, "Music");
    await expect.poll(() => inspector().queryByText(/mounted at/)).toBeNull();
  });

  it("follows the chosen path", async () => {
    const user = userEvent.setup();
    await openWithMounts(user, "~/Music/");
    await user.clear(mountAs());

    await changePath(user, "~/Documents/Receipts/");
    expect(mountAs().value).toBe("/receipts");
    await changePath(user, "~/Documents/Invoices/");
    expect(mountAs().value).toBe("");
  });

  it("does not replace what the user typed", async () => {
    const user = userEvent.setup();
    await openWithMounts(user, "~/Documents/Invoices/");
    await user.type(mountAs(), "/mine");

    await changePath(user, "~/Music/");

    expect(mountAs().value).toBe("/mine");
  });
});

it("keeps one rule for a file, even when it is typed like a folder", async () => {
  const user = userEvent.setup();
  const api = createMockApi();
  await api.paths.share({ path: "~/Documents/budget.xlsx", access: "read-only" });
  openPaths(api);
  await enterPath(user, "~/Documents/budget.xlsx/");

  await user.click(dialog().getByRole("radio", { name: /Read and write/ }));
  expect(await dialog().findByText(/change and delete this file/)).toBeTruthy();
  await user.click(submitButton());

  const row = await findRow("budget.xlsx");
  expect(await within(row).findByText("Read and write")).toBeTruthy();
  expect(screen.getAllByRole("row", { name: /^budget\.xlsx / })).toHaveLength(1);
});

it("stages a change of only the path inside containers", async () => {
  const user = userEvent.setup();
  openPaths();
  await enterPath(user, "~/Projects/");
  await user.type(dialog().getByLabelText("Mount as"), "/work");

  await user.click(submitButton());

  await selectRow(user, "Projects");
  expect(await inspector().findByText("Read only, mounted at /work")).toBeTruthy();
});

it("still accepts a typed path when folders cannot be listed", async () => {
  const user = userEvent.setup();
  openPaths(createMockApi(scenarios["reactor-down"]));

  await enterPath(user, "~/Music/");

  expect(await dialog().findByText(/Type the full path instead/)).toBeTruthy();
  expect(await dialog().findByText(/could not be checked yet/)).toBeTruthy();
  await expect.poll(() => submitButton().disabled).toBe(false);
});

it("finds a path in a folder that is a link", async () => {
  const user = userEvent.setup();
  const api = createMockApi();
  const { browse } = api.paths;
  // Vessel answers with the folder behind the link, as macOS does for /tmp.
  api.paths.browse = async (folder, hidden) => {
    const listing = await browse(folder, hidden);
    return listing && { ...listing, entries: listing.entries.map((entry) => ({ ...entry, path: `/private${entry.path}` })) };
  };
  openPaths(api);

  await enterPath(user, "~/Music/");

  await expect.poll(() => submitButton().disabled).toBe(false);
});

it("offers no Mount as when the server cannot mount a path elsewhere", async () => {
  const user = userEvent.setup();
  const api = createMockApi();
  api.paths.customMounts = false;
  openPaths(api);

  await enterPath(user, "~/Music/");

  expect(dialog().queryByLabelText("Mount as")).toBeNull();
});
