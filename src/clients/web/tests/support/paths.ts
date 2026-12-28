/** Opens the Paths view and its dialog. */
import { screen } from "@testing-library/svelte";
import type { UserEvent } from "@testing-library/user-event";
import type { AltarApi } from "#lib/api/context.ts";
import PathsView from "#lib/nexus/paths/PathsView.svelte";
import { dialog, openNexus } from "./nexus.ts";

export const openPaths = (api?: AltarApi) => openNexus(PathsView, "/nexus/paths", api);

/** Open the Share a path dialog and enter a path. */
export async function enterPath(user: UserEvent, path: string): Promise<void> {
  await user.click(await screen.findByRole("button", { name: "Share path" }));
  await user.click(dialog().getByLabelText("Path"));
  await user.paste(path);
}
