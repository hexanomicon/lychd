/** Sharing a path, changing its access and ending the sharing. */
import { within } from "@testing-library/svelte";
import userEvent from "@testing-library/user-event";
import { expect, it } from "vitest";
import { createMockApi } from "#mocks/index.ts";
import { scenarios } from "#mocks/scenarios.ts";
import { type EditCase, testEdits } from "../../support/edits.ts";
import { dialog, findRow, inspector, selectRow } from "../../support/nexus.ts";
import { enterPath, openPaths } from "../../support/paths.ts";

const edits: EditCase[] = [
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

testEdits(openPaths, "Contracts", edits);

it("applies a change at once when the Codex is writable", async () => {
  const user = userEvent.setup();
  openPaths(createMockApi(scenarios.writable));
  await selectRow(user, "Contracts");
  await user.click(inspector().getByRole("button", { name: "Make read and write" }));

  await user.click(dialog().getByRole("button", { name: "Save" }));

  expect(await within(await findRow("Contracts")).findByText("Read and write")).toBeTruthy();
  expect(within(await findRow("Contracts")).getByText("Active")).toBeTruthy();
});

it("saves a change that waits for a restart", async () => {
  const user = userEvent.setup();
  openPaths(createMockApi(scenarios["restart-only"]));
  await selectRow(user, "Contracts");
  await user.click(inspector().getByRole("button", { name: "Make read and write" }));
  expect(dialog().getByText(/It waits for a restart/)).toBeTruthy();

  await user.click(dialog().getByRole("button", { name: "Save" }));

  expect(await within(await findRow("Contracts")).findByText("Restart required")).toBeTruthy();
});

it("says which access remains through a shared parent", async () => {
  const user = userEvent.setup();
  openPaths();
  await selectRow(user, "site");

  await user.click(inspector().getByRole("button", { name: "Stop sharing" }));

  expect(dialog().getByText("Read only, through ~/Projects/")).toBeTruthy();
  expect(dialog().getByText(/remains reachable through it/)).toBeTruthy();
});
