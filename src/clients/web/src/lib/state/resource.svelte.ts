/**
 * A value loaded from the API. It keeps the last good value while it reloads.
 *
 * Create it while a component sets up. It loads again whenever a reactive value that `load` reads changes.
 */
export class Resource<T> {
  data = $state.raw<T>();
  failed = $state(false);
  readonly #load: () => Promise<T>;
  #latest = 0;

  /** @param load Fetches the value. */
  constructor(load: () => Promise<T>) {
    this.#load = load;
    $effect(() => {
      void this.refresh();
    });
  }

  async refresh(): Promise<void> {
    // Answers can arrive out of order, so only the latest request may set the value.
    const request = ++this.#latest;
    this.failed = false;
    try {
      const data = await this.#load();
      if (request === this.#latest) this.data = data;
    } catch {
      if (request === this.#latest) this.failed = true;
    }
  }
}
