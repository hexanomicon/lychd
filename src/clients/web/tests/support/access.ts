/** Opens the Users and Sigils views and their dialogs. */
import { screen } from "@testing-library/svelte";
import type { UserEvent } from "@testing-library/user-event";
import type { AccessApi } from "#lib/api/access.ts";
import type { AltarApi } from "#lib/api/context.ts";
import SigilsView from "#lib/nexus/access/sigils/SigilsView.svelte";
import UsersView from "#lib/nexus/access/users/UsersView.svelte";
import { createMockApi } from "#mocks/index.ts";
import { dialog, inspector, openNexus, selectRow } from "./nexus.ts";

export const openUsers = (api?: AltarApi) => openNexus(UsersView, "/nexus/users", api);
export const openSigils = (api?: AltarApi) => openNexus(SigilsView, "/nexus/sigils", api);

/** A mock API that answers some Access requests differently. */
export function withAccess(answers: Partial<AccessApi>): AltarApi {
  const api = createMockApi();
  return { ...api, access: { ...api.access, ...answers } };
}

/** Open the Add a user dialog and enter a name. */
export async function enterName(user: UserEvent, name: string): Promise<void> {
  await user.click(await screen.findByRole("button", { name: "Add user" }));
  await user.type(dialog().getByLabelText("Name"), name);
}

/** Open the Edit Sigils dialog of a user, and check or uncheck Sigils. */
export async function toggleSigils(user: UserEvent, name: string, sigils: string[]): Promise<void> {
  await selectRow(user, name);
  await user.click(inspector().getByRole("button", { name: "Edit Sigils" }));
  for (const sigil of sigils) await user.click(sigilBox(sigil));
}

/** Open a dialog from the actions of a Sigil. */
export async function openSigilDialog(
  user: UserEvent,
  sigil: string,
  action: "Edit" | "Copy" | "Remove",
): Promise<void> {
  await selectRow(user, sigil);
  await user.click(inspector().getByRole("button", { name: action }));
}

/** Check or uncheck permissions, unfolding their areas first. */
export async function togglePermissions(user: UserEvent, labels: string[]): Promise<void> {
  for (const label of labels) {
    const area = permissionBox(label).closest("details")!;
    if (!area.open) await user.click(area.querySelector("summary")!);
    await user.click(permissionBox(label));
  }
}

export const permissionBox = (label: string) =>
  dialog().getByRole<HTMLInputElement>("checkbox", { name: new RegExp(`^${label}`) });

export const sigilBox = (sigil: string) =>
  dialog().getByRole<HTMLInputElement>("checkbox", { name: new RegExp(`^${sigil} `) });
