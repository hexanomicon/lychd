/** Keeps mock data for as long as the browser tab is open, and fails saves when a scenario asks for it. */
import type { Scenario } from "./scenarios.ts";

export interface Store<T> {
  read(): T;
  write(value: T): void;
}

/**
 * Create a store in the browser session.
 * @param key Names the stored value.
 * @param initial The value until something is saved. It is copied, so the sample data never changes.
 */
export function createStore<T>(key: string, initial: T): Store<T> {
  return {
    read() {
      const saved = sessionStorage.getItem(key);
      return saved ? (JSON.parse(saved) as T) : structuredClone(initial);
    },
    write(value) {
      sessionStorage.setItem(key, JSON.stringify(value));
    },
  };
}

/** Create the check that every save runs first. It throws as often as the scenario asks. */
export function createSaveCheck({ failingSaves }: Scenario): () => void {
  let left = failingSaves;
  return () => {
    if (left === 0) return;
    left -= 1;
    throw new Error("Vessel did not answer, so nothing was saved.");
  };
}
