/** Reading who can sign in and what each person may do. */
import { screen, within } from "@testing-library/svelte";
import userEvent from "@testing-library/user-event";
import { expect, it } from "vitest";
import type { User } from "#lib/api/access.ts";
import { createMockApi } from "#mocks/index.ts";
import { scenarios } from "#mocks/scenarios.ts";
import { openUsers, withAccess } from "../../support/access.ts";
import { findRow, inspector, selectRow, sidebar } from "../../support/nexus.ts";

it("lists the current user first and the others by name", async () => {
  openUsers();
  await findRow("Magus");

  const names = screen.getAllByRole("rowheader").map((cell) => cell.querySelector("b")?.textContent);

  expect(names).toEqual(["Magus", "Ada", "Ivo", "Lin", "Noor"]);
  expect(within(await findRow("Magus")).getByText("You")).toBeTruthy();
});

it("shows each user's Sigils, end date, status and last activity", async () => {
  openUsers();

  expect((await findRow("Magus")).textContent).toMatch(/Owner.*Active.*Now/s);
  expect((await findRow("Noor")).textContent).toMatch(/Member until \d+ \w+.*Active/s);
  expect((await findRow("Ivo")).textContent).toMatch(/Member.*Docs editor.*Invited.*Link until/s);
});

it("shows every status, and crosses out a removed user", async () => {
  const active = { owner: false, grants: [{ sigil: "member" }] };
  const user = (id: string, rest: Partial<User>): User => ({ id, name: id, devices: [], history: [], ...rest });
  openUsers(
    withAccess({
      users: async () => [
        user("Expired", { active, state: "invited", linkExpiresAt: new Date(0).toISOString() }),
        user("New", { draft: active, codex: "staged" }),
        user("Refused", { active, state: "suspended", codex: "out-of-date" }),
        user("Removed", { active, state: "removed", codex: "staged" }),
        user("Saved", { active, state: "active", codex: "restart-required" }),
      ],
    }),
  );

  expect((await findRow("Expired")).textContent).toMatch(/Invited.*Link expired/s);
  expect((await findRow("New")).textContent).toMatch(/Member.*Staged/s);
  expect((await findRow("Refused")).textContent).toMatch(/Suspended.*Out of date/s);
  expect((await findRow("Removed")).textContent).toMatch(/Removed.*Staged/s);
  expect((await findRow("Removed")).className).toContain("struck");
  expect((await findRow("Saved")).textContent).toMatch(/Active.*Restart required/s);
});

it("explains what the selected user holds, can do and is signed in on", async () => {
  const user = userEvent.setup();
  openUsers();

  await selectRow(user, "Ivo");
  await user.click(inspector().getByText("Loom"));

  expect(inspector().getByText("runes/access/users/ivo.toml")).toBeTruthy();
  expect(inspector().getByRole("link", { name: "Docs editor" }).getAttribute("href")).toBe(
    "/nexus/sigils?open=docs-editor",
  );
  expect(inspector().getByText("Edit workflows").textContent).toContain("Update docs");
  expect(inspector().getByText("No device")).toBeTruthy();

  await selectRow(user, "Ada");
  expect(inspector().getByText(/Tether peer ada-phone/)).toBeTruthy();
  expect(inspector().getByText(/Operator given by Magus/)).toBeTruthy();
});

it("is closed to a user without Manage access", async () => {
  openUsers(createMockApi(scenarios["as-viewer"]));

  expect(await screen.findByText("Manage access")).toBeTruthy();
  expect(screen.queryByRole("table")).toBeNull();
  expect(sidebar().queryByRole("link", { name: "Users" })).toBeNull();
});
