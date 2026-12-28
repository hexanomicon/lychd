/** The Codex status in the Nexus sidebar and the draft it opens. */
import { screen, within } from "@testing-library/svelte";
import userEvent from "@testing-library/user-event";
import { expect, it } from "vitest";
import { createMockApi } from "#mocks/index.ts";
import { scenarios } from "#mocks/scenarios.ts";
import { dialog, findRow, inspector, queryRow, selectRow, sidebar } from "../support/nexus.ts";
import { openPaths } from "../support/paths.ts";

/** Open Paths with a new path and an access change in the draft. */
async function openWithDraft() {
  const api = createMockApi();
  await api.paths.share({ path: "~/Music", access: "read-only" });
  await api.paths.share({ path: "~/Projects/", access: "read-write" });
  openPaths(api);
  await findRow("Music");
}

it("warns that code can change the settings while the Codex is writable", async () => {
  openPaths(createMockApi(scenarios.writable));

  expect(await sidebar().findByText("Writable")).toBeTruthy();
  expect(sidebar().getByText(/can change these settings/)).toBeTruthy();
});

it("keeps the mode and the draft reachable when the sidebar is collapsed", async () => {
  const user = userEvent.setup();
  await openWithDraft();
  await user.click(screen.getByRole("button", { name: "Collapse Nexus navigation" }));

  await user.click(sidebar().getByRole("button", { name: "Codex locked, 2 staged. Review draft" }));

  expect(dialog().getAllByRole("listitem")).toHaveLength(2);
});

it("warns in the collapsed sidebar when the status cannot be loaded again", async () => {
  const user = userEvent.setup();
  const api = createMockApi();
  const { status } = api.codex;
  openPaths(api);
  await user.click(screen.getByRole("button", { name: "Collapse Nexus navigation" }));
  await selectRow(user, "Projects");
  await user.click(inspector().getByRole("button", { name: "Stop sharing" }));
  api.codex.status = () => Promise.reject(new Error("Vessel did not answer"));
  await user.click(dialog().getByRole("button", { name: "Stage removal" }));
  const retry = await sidebar().findByRole("button", { name: /may be out of date. Try again/ });

  api.codex.status = status;
  await user.click(retry);

  expect(await sidebar().findByRole("button", { name: "Codex locked, 1 staged. Review draft" })).toBeTruthy();
  expect(sidebar().queryByRole("alert")).toBeNull();
});

it("discards one change and keeps the others", async () => {
  const user = userEvent.setup();
  await openWithDraft();
  await user.click(sidebar().getByRole("button", { name: "Review draft" }));

  const music = within(dialog().getByRole("listitem", { name: "~/Music/" }));
  expect(music.getByText("Not shared")).toBeTruthy();
  await user.click(music.getByRole("button", { name: "Discard this change" }));

  await expect.poll(() => dialog().getAllByRole("listitem")).toHaveLength(1);
  expect(queryRow("Music")).toBeNull();
  expect(within(await findRow("Projects")).getByText("Draft: Read and write")).toBeTruthy();
});

it("shows the access that a removed path keeps through its parent", async () => {
  const user = userEvent.setup();
  const api = createMockApi();
  await api.paths.stopSharing("/home/magus/Projects/site/");
  openPaths(api);

  await user.click(await screen.findByRole("button", { name: "Review draft" }));

  expect(dialog().getByText("Read only, through ~/Projects/")).toBeTruthy();
});

it("discards the selected path's change from the Inspector", async () => {
  const user = userEvent.setup();
  await openWithDraft();
  await user.click(within(await findRow("Projects")).getByRole("button"));

  await user.click(inspector().getByRole("button", { name: "Discard this change" }));

  expect(await within(await findRow("Projects")).findByText("Active")).toBeTruthy();
  expect(inspector().getByRole("button", { name: "Make read and write" })).toBeTruthy();
});
