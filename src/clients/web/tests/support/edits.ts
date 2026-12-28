/** What every Nexus edit has in common: saving, cancelling and trying again after a failure. */
import { screen, within } from "@testing-library/svelte";
import userEvent, { type UserEvent } from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import type { AltarApi } from "#lib/api/context.ts";
import { createMockApi } from "#mocks/index.ts";
import { scenarios } from "#mocks/scenarios.ts";
import { dialog, findRow, queryRow } from "./nexus.ts";

export interface EditCase {
  edit: string;
  /** The row the edit changes or adds. */
  row: string;
  /** Opens the dialog and enters the change. */
  begin: (user: UserEvent) => Promise<void>;
  submit: string;
  /** What the row says once the change is staged. */
  saved: string;
  /** What the dialog still shows after a failed save. */
  kept: () => HTMLElement;
}

/** Press a dialog button once the dialog has checked the change. */
export async function press(user: UserEvent, name: string): Promise<void> {
  await expect.poll(() => dialog().getByRole<HTMLButtonElement>("button", { name }).disabled).toBe(false);
  await user.click(dialog().getByRole("button", { name }));
}

/**
 * Test the edits of one view.
 * @param open Opens the view. Opening it twice is like reloading the page.
 * @param anyRow A row that is always there, to tell that the list has loaded.
 * @param edits The edits to test.
 */
export function testEdits(open: (api?: AltarApi) => { unmount: () => void }, anyRow: string, edits: EditCase[]): void {
  describe.each(edits)("$edit", ({ row, begin, submit, saved, kept }) => {
    it("shows the saved change when the view is opened again", async () => {
      const user = userEvent.setup();
      const { unmount } = open();
      await begin(user);
      await press(user, submit);
      expect(await within(await findRow(row)).findByText(saved)).toBeTruthy();
      expect(screen.queryByRole("dialog")).toBeNull();

      unmount();
      open();

      expect(within(await findRow(row)).getByText(saved)).toBeTruthy();
    });

    it("keeps the original when it is cancelled", async () => {
      const user = userEvent.setup();
      const { unmount } = open();
      await findRow(anyRow);
      const original = queryRow(row)?.textContent;
      await begin(user);

      await press(user, "Cancel");
      expect(screen.queryByRole("dialog")).toBeNull();
      expect(queryRow(row)?.textContent).toBe(original);

      unmount();
      open();
      await findRow(anyRow);
      expect(queryRow(row)?.textContent).toBe(original);
    });

    it("keeps the edit after a failed save, so it can be tried again", async () => {
      const user = userEvent.setup();
      open(createMockApi(scenarios["save-fails"]));
      await begin(user);
      await press(user, submit);

      expect((await dialog().findByRole("alert")).textContent).toContain("nothing was saved");
      expect(kept()).toBeTruthy();

      await press(user, submit);
      expect(await within(await findRow(row)).findByText(saved)).toBeTruthy();
      expect(screen.queryByRole("dialog")).toBeNull();
    });
  });
}
