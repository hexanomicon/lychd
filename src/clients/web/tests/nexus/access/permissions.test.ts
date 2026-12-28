/** Views hide the actions that the signed-in user may not take. */
import { screen } from "@testing-library/svelte";
import userEvent from "@testing-library/user-event";
import { expect, it } from "vitest";
import { createMockApi } from "#mocks/index.ts";
import { scenarios } from "#mocks/scenarios.ts";
import { dialog, findRow, inspector, selectRow, sidebar } from "../../support/nexus.ts";
import { openPaths } from "../../support/paths.ts";

it("shows Paths without its actions to a viewer", async () => {
  const user = userEvent.setup();
  openPaths(createMockApi(scenarios["as-viewer"]));

  await selectRow(user, "Contracts");

  expect(inspector().getByText(/can read files in this folder/)).toBeTruthy();
  expect(inspector().queryByRole("button", { name: "Make read and write" })).toBeNull();
  expect(inspector().queryByRole("button", { name: "Stop sharing" })).toBeNull();
  expect(screen.queryByRole("button", { name: "Share path" })).toBeNull();
});

it("shows a viewer the draft, but no way to discard a change", async () => {
  const user = userEvent.setup();
  await createMockApi().paths.stopSharing("/home/magus/Documents/Contracts/");
  openPaths(createMockApi(scenarios["as-viewer"]));
  await findRow("Contracts");

  await user.click(sidebar().getByRole("button", { name: "Review draft" }));

  expect(dialog().getByRole("listitem", { name: "~/Documents/Contracts/" })).toBeTruthy();
  expect(dialog().queryByRole("button", { name: "Discard this change" })).toBeNull();
});
