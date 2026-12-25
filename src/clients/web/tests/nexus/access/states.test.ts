/** Users in the less common states: one owner, a refused draft, a pending restart and an unreachable Reactor. */
import { screen, within } from "@testing-library/svelte";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { createMockApi } from "#mocks/index.ts";
import { scenarios } from "#mocks/scenarios.ts";
import { enterName, openUsers } from "../../support/access.ts";
import { press } from "../../support/edits.ts";
import { dialog, findRow, inspector, selectRow, sidebar } from "../../support/nexus.ts";

describe("an instance with only its owner", () => {
  it("offers to add someone, until there is someone", async () => {
    const user = userEvent.setup();
    openUsers(createMockApi(scenarios.solo));
    const title = await screen.findByRole("heading", { name: "Only you can use this instance" });
    const empty = within(title.parentElement!);
    expect(empty.getByRole("link", { name: "View Sigils" }).getAttribute("href")).toBe("/nexus/sigils");

    await user.click(empty.getByRole("button", { name: "Add user" }));
    await user.type(dialog().getByLabelText("Name"), "Ravi");
    await press(user, "Stage change");

    expect(await findRow("Ravi")).toBeTruthy();
    expect(screen.queryByText("Only you can use this instance")).toBeNull();
  });

  it("shows from where Altar can be reached, and how to recover the account", async () => {
    const user = userEvent.setup();
    openUsers(createMockApi(scenarios.solo));

    await selectRow(user, "Magus");

    const reach = within((await inspector().findByText("Who can reach Altar")).closest("section")!);
    expect((await reach.findByText("Tether peers")).parentElement?.textContent).toMatch(/magus-laptop.*Open/s);
    expect(reach.getByText("Local network").parentElement?.textContent).toContain("Closed");
    expect(inspector().getByText("lychd recovery")).toBeTruthy();
    expect(inspector().getByRole("button", { name: "Sign out other devices" })).toBeTruthy();
  });
});

it("keeps a reduction in force after the host refused the draft", async () => {
  openUsers(createMockApi(scenarios["draft-refused"]));

  expect((await findRow("Noor")).textContent).toMatch(/Removed.*Out of date/s);
  expect((await findRow("Ravi")).textContent).toMatch(/Member.*Out of date/s);
  expect((await findRow("Ivo")).textContent).toMatch(/Invited.*Link expired/s);
});

it("marks Users in the sidebar while a reduction is staged or a link has expired", async () => {
  const { unmount } = openUsers();
  await findRow("Magus");
  expect(sidebar().getByRole("link", { name: "Users", description: "" })).toBeTruthy();
  unmount();

  openUsers(createMockApi(scenarios["draft-refused"]));

  expect(
    await screen.findByRole("link", {
      name: "Users",
      description: "Noor lost access before the host applied it. The sign-in link of Ivo has expired.",
    }),
  ).toBeTruthy();
});

it("marks Sigils in the sidebar while a permission taken away waits for the host", async () => {
  await createMockApi().access.saveSigil({ id: "member", name: "Member", access: { "use-bridge": "all" } });
  openUsers();

  const description = "Member lost access before the host applied it.";
  expect(await screen.findByRole("link", { name: "Sigils", description })).toBeTruthy();
});

it("says that an addition waits for a restart", async () => {
  const user = userEvent.setup();
  openUsers(createMockApi(scenarios["restart-only"]));
  await enterName(user, "Ravi");
  expect(dialog().getByText("Ravi cannot sign in until Vessel restarts.")).toBeTruthy();

  await press(user, "Save");

  expect(within(await findRow("Ravi")).getByText("Restart required")).toBeTruthy();
});

it("shows an unreachable Reactor in the sidebar, and explains it in the view", async () => {
  openUsers(createMockApi(scenarios["reactor-down"]));

  expect(await sidebar().findByText("Unreachable")).toBeTruthy();
  expect(screen.getByText(/Users shows the last known state/)).toBeTruthy();
});
