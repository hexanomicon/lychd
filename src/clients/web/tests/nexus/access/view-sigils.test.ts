/** Reading what each Sigil allows and who holds it. */
import { screen, within } from "@testing-library/svelte";
import userEvent from "@testing-library/user-event";
import { expect, it } from "vitest";
import { createMockApi } from "#mocks/index.ts";
import { scenarios } from "#mocks/scenarios.ts";
import { openSigils } from "../../support/access.ts";
import { findRow, inspector, selectRow } from "../../support/nexus.ts";

it("separates the defaults from the Sigils created here", async () => {
  openSigils();
  await findRow("Operator");

  const names = (section: string) =>
    within(screen.getByRole("region", { name: section }))
      .getAllByRole("rowheader")
      .map((cell) => cell.querySelector("b")?.textContent);

  expect(names("Defaults")).toEqual(["Operator", "Member", "Viewer"]);
  expect(names("Custom")).toEqual(["Docs editor", "Access manager"]);
});

it("counts the permissions of a Sigil and names its holders", async () => {
  openSigils();

  expect((await findRow("Operator")).textContent).toMatch(/11.*Ada.*Active/s);
  expect((await findRow("Member")).textContent).toMatch(/5.*Noor, Ivo.*Active/s);
});

it("lists what the selected Sigil allows by area, with named items", async () => {
  const user = userEvent.setup();
  openSigils();

  await selectRow(user, "Docs editor");
  await user.click(inspector().getByText("Loom"));

  expect(inspector().getByText("Run workflows")).toBeTruthy();
  expect(inspector().getByText("Edit workflows").textContent).toContain("Update docs");
  expect(inspector().queryByText("Orb")).toBeNull();
  expect(inspector().getByRole("link", { name: "Ivo" }).getAttribute("href")).toBe("/nexus/users?open=ivo");
});

it("names the holders to a viewer, without a link to Users", async () => {
  const user = userEvent.setup();
  openSigils(createMockApi(scenarios["as-viewer"]));

  await selectRow(user, "Member");

  expect(inspector().getByText("Noor")).toBeTruthy();
  expect(inspector().queryByRole("link", { name: "Noor" })).toBeNull();
});
