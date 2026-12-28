/**
 * One edit in progress. It works on its own value, so cancelling is simply dropping the edit.
 * A failed save keeps the value and explains the failure, so the user can try again.
 */
export class Edit<T> {
  value: T = $state()!;
  saving = $state(false);
  error = $state<string>();
  readonly #save: (value: T) => Promise<void>;

  /**
   * @param initial The value the edit starts from.
   * @param save Sends the value to the API. It rejects when the value was not saved.
   */
  constructor(initial: T, save: (value: T) => Promise<void>) {
    this.value = initial;
    this.#save = save;
  }

  /** Save the value. Resolves to whether that succeeded. */
  async submit(): Promise<boolean> {
    if (this.saving) return false;
    this.saving = true;
    this.error = undefined;
    try {
      await this.#save($state.snapshot(this.value) as T);
      return true;
    } catch (error) {
      this.error = error instanceof Error ? error.message : "The change could not be saved.";
      return false;
    } finally {
      this.saving = false;
    }
  }
}
