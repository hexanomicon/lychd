/** Reading the Paths list and the Inspector. */
import { screen, within } from "@testing-library/svelte";
import userEvent from "@testing-library/user-event";
import { expect, it } from "vitest";
import type { PathStatus } from "#lib/api/paths.ts";
import { createMockApi } from "#mocks/index.ts";
import { scenarios } from "#mocks/scenarios.ts";
import { findRow, inspector, selectRow } from "../../support/nexus.ts";
import { openPaths } from "../../support/paths.ts";

it("lists operator paths and LychD paths separately", async () => {
  openPaths();

  const names = async (group: string) =>
    within(await screen.findByRole("region", { name: group }))
      .getAllByRole("rowheader")
      .map((header) => header.querySelector("b")?.textContent);

  expect(await names("Shared by the operator")).toEqual(["Contracts", "Drafts", "Projects", "site"]);
  expect(await names("Kept by LychD")).toEqual([
    "Workspace",
    "Settings (Codex)",
    "Models",
    "Cache",
    "Database",
    "Extensions",
  ]);
});

it.each<[PathStatus, string]>([
  ["active", "Active"],
  ["missing", "Missing"],
  ["staged", "Staged"],
  ["removal-staged", "Removal staged"],
  ["restart-required", "Restart required"],
  ["out-of-date", "Out of date"],
])("shows the status %s as %s", async (status, text) => {
  const api = createMockApi();
  const snapshot = await api.paths.list();
  const [first, ...rest] = snapshot.entries;
  api.paths.list = async () => ({ ...snapshot, entries: [{ ...first!, status }, ...rest] });
  openPaths(api);

  expect(within(await findRow("Contracts")).getByText(text)).toBeTruthy();
});

it("explains a nested path in the Inspector", async () => {
  const user = userEvent.setup();
  openPaths();

  await selectRow(user, "site");

  expect(inspector().getByRole("heading", { name: "site" })).toBeTruthy();
  expect(inspector().getByText("/home/magus/Projects/site/")).toBeTruthy();
  expect(inspector().getByText(/can read, create, change and delete/)).toBeTruthy();
  expect(inspector().getByText("Overrides the read only access inherited from ~/Projects/.")).toBeTruthy();
});

it("closes the Inspector on Escape and returns the focus to the row", async () => {
  const user = userEvent.setup();
  openPaths();
  const site = within(await findRow("site")).getByRole("button");
  await user.click(site);
  await user.click(screen.getByRole("heading", { name: "site" }));
  expect(document.activeElement).not.toBe(site);

  await user.keyboard("{Escape}");

  expect(screen.queryByRole("complementary")).toBeNull();
  expect(document.activeElement).toBe(site);
});

it("offers a retry when the paths cannot be loaded", async () => {
  const user = userEvent.setup();
  const api = createMockApi();
  const { list } = api.paths;
  api.paths.list = () => Promise.reject(new Error("Vessel did not answer"));
  openPaths(api);
  const retry = await screen.findByRole("button", { name: "Try again" });

  api.paths.list = list;
  await user.click(retry);

  expect(await findRow("Contracts")).toBeTruthy();
});

it("offers no actions for a path that LychD keeps", async () => {
  const user = userEvent.setup();
  openPaths();

  await selectRow(user, "Database");

  expect(inspector().getByText(/could corrupt the database/)).toBeTruthy();
  expect(inspector().queryByRole("button", { name: "Stop sharing" })).toBeNull();
});

it("says when Paths cannot confirm a change because Reactor is unreachable", async () => {
  openPaths(createMockApi(scenarios["reactor-down"]));

  expect(await screen.findByText(/cannot confirm that a change took effect/)).toBeTruthy();
});
