/** Opens the Paths view and finds its parts the way a user would. */
import { render, screen, within } from "@testing-library/svelte";
import type { UserEvent } from "@testing-library/user-event";
import PathsView from "#lib/nexus/paths/PathsView.svelte";
import { createMockApi } from "#mocks/index.ts";
import NexusPage from "./NexusPage.svelte";

/** Open Paths. A new mock API reads the same session, so opening it twice is like reloading the page. */
export const openPaths = (api = createMockApi()) => render(NexusPage, { props: { api, view: PathsView } });

const named = (name: string) => ({ name: new RegExp(`^${name} `) });
export const findRow = (name: string) => screen.findByRole("row", named(name));
export const queryRow = (name: string) => screen.queryByRole("row", named(name));

export const inspector = () => within(screen.getByRole("complementary", { name: "Side panel" }));
export const sidebar = () => within(screen.getByRole("navigation", { name: "Nexus" }));
export const dialog = () => within(screen.getByRole("dialog"));

export async function selectRow(user: UserEvent, name: string): Promise<void> {
  await user.click(within(await findRow(name)).getByRole("button"));
}

/** Open the Share a path dialog and enter a path. */
export async function enterPath(user: UserEvent, path: string): Promise<void> {
  await user.click(await screen.findByRole("button", { name: "Share path" }));
  await user.click(dialog().getByLabelText("Path"));
  await user.paste(path);
}
