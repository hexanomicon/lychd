/** Keeps the keyboard focus from being lost when a focused control disappears, such as after a save. */

/**
 * Move the focus to an element when the focused control inside it is removed. Attach it to an element that stays.
 * @param node The element that takes over the focus.
 * @returns Stops watching the element.
 */
export function keepFocus(node: HTMLElement): () => void {
  let last: Node | undefined;

  const observer = new MutationObserver(() => {
    if (!last || last.isConnected) return;
    last = undefined;
    // The browser moves a lost focus to the body. Anywhere else, the user has moved it.
    if (document.activeElement !== document.body) return;
    node.tabIndex = -1;
    node.focus({ preventScroll: true });
  });
  const remember = (event: FocusEvent): void => {
    last = event.target as Node;
  };

  node.addEventListener("focusin", remember);
  observer.observe(node, { childList: true, subtree: true });
  return () => {
    node.removeEventListener("focusin", remember);
    observer.disconnect();
  };
}
