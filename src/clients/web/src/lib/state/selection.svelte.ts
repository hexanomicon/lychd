/** The selected list row and the side panel that describes it. */
import { tick } from "svelte";

export class Selection {
  key = $state<string>();
  panelOpen = $state(false);
  #row: HTMLElement | undefined;

  /** @param key Selects an entry from the start, for a link that leads to it. */
  constructor(key?: string) {
    this.key = key;
    this.panelOpen = key !== undefined;
  }

  /**
   * Select a row and open the side panel.
   * @param key Identifies the selected entry.
   * @param row The control that gets the focus back when the panel closes.
   */
  select(key: string, row?: HTMLElement): void {
    this.key = key;
    this.#row = row;
    this.panelOpen = true;
  }

  /** Close the side panel and return the focus to the selected row. */
  async close(): Promise<void> {
    this.panelOpen = false;
    // In a narrow window the row is hidden until the page has updated.
    await tick();
    this.#row?.focus();
  }
}
