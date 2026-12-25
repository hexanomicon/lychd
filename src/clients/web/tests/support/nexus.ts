/** Opens a Nexus view and finds its parts the way a user would. */
import { render, screen, within } from "@testing-library/svelte";
import type { UserEvent } from "@testing-library/user-event";
import type { Component } from "svelte";
import { createMockApi } from "#mocks/index.ts";
import NexusPage from "./NexusPage.svelte";

/** Open a view. A new mock API reads the same session, so opening a view twice is like reloading the page. */
export const openNexus = (view: Component, pathname: string, api = createMockApi()) =>
  render(NexusPage, { props: { api, view, pathname } });

const named = (name: string) => ({ name: new RegExp(`^${name} `) });
export const findRow = (name: string) => screen.findByRole("row", named(name));
export const queryRow = (name: string) => screen.queryByRole("row", named(name));

export const inspector = () => within(screen.getByRole("complementary", { name: "Side panel" }));
export const sidebar = () => within(screen.getByRole("navigation", { name: "Nexus" }));
export const dialog = () => within(screen.getByRole("dialog"));

export async function selectRow(user: UserEvent, name: string): Promise<void> {
  await user.click(within(await findRow(name)).getByRole("button"));
}
