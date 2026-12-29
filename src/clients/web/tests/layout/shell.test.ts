/** The Altar layout: navigation, collapsing columns and the side panel. */
import { render, screen, within } from "@testing-library/svelte";
import userEvent from "@testing-library/user-event";
import { expect, it } from "vitest";
import GlobalNav from "#lib/components/layout/GlobalNav.svelte";
import SectionNav from "#lib/components/layout/SectionNav.svelte";
import { nexusNavigation } from "#lib/nexus/navigation.ts";
import { createMockApi } from "#mocks/index.ts";
import UsersView from "#lib/nexus/access/users/UsersView.svelte";
import { openNexus, sidebar } from "../support/nexus.ts";
import { openPaths } from "../support/paths.ts";

it("marks the open section and view", () => {
  render(GlobalNav, { pathname: "/nexus/paths", userName: "Magus" });
  render(SectionNav, { title: "Nexus", groups: nexusNavigation, pathname: "/nexus/paths" });

  const current = screen.getAllByRole("link", { current: "page" });
  expect(current.map((link) => link.textContent?.trim())).toEqual(["Nexus", "Paths"]);
});

it("shows Bridge as a destination that is not available yet", () => {
  render(GlobalNav, { pathname: "/nexus/paths", userName: "Magus" });

  const bridge = screen.getByRole("link", { name: "Bridge" });
  expect(bridge.getAttribute("aria-disabled")).toBe("true");
  expect(bridge.hasAttribute("href")).toBe(false);
});

it("keeps every link named when a column is collapsed", async () => {
  const user = userEvent.setup();
  render(SectionNav, { title: "Nexus", groups: nexusNavigation, pathname: "/nexus/paths" });
  const nav = within(screen.getByRole("navigation", { name: "Nexus" }));

  await user.click(nav.getByRole("button", { name: "Collapse Nexus navigation" }));

  expect(nav.queryByText("Paths")).toBeNull();
  expect(nav.getByRole("link", { name: "Paths" }).getAttribute("href")).toBe("/nexus/paths");
  expect(nav.getByRole("button", { name: "Expand Nexus navigation" })).toBeTruthy();
});

it("opens and closes the side panel", async () => {
  const user = userEvent.setup();
  openPaths();
  expect(screen.queryByRole("complementary")).toBeNull();

  await user.click(screen.getByRole("button", { name: "Show side panel" }));
  expect(within(screen.getByRole("complementary")).getByText(/Select a path/)).toBeTruthy();

  await user.click(screen.getByRole("button", { name: "Hide side panel" }));
  expect(screen.queryByRole("complementary")).toBeNull();
});

it("does not open a view that the server cannot serve", () => {
  openNexus(UsersView, "/nexus/users", { ...createMockApi(), unavailable: ["Users"] });

  expect(sidebar().getByRole("link", { name: "Users" }).hasAttribute("href")).toBe(false);
  expect(sidebar().getByRole("link", { name: "Sigils" }).hasAttribute("href")).toBe(true);
  expect(screen.getByRole("main").textContent).toBe("Vessel does not have Users yet.");
});
