<!-- @component The right panel. Its tabs are the same across Altar, and the open view fills the Inspector. -->
<script lang="ts">
  import type { Snippet } from "svelte";
  import Button from "#lib/components/controls/Button.svelte";
  import Icon from "#lib/components/controls/Icon.svelte";
  import IconButton from "#lib/components/controls/IconButton.svelte";

  let { inspector, onback }: { inspector: Snippet; onback: () => void } = $props();

  /** In a narrow window the panel covers the focused row, so the focus moves to Back. */
  function focusWhenShown(back: HTMLElement): void {
    if (back.offsetParent) back.querySelector("button")?.focus();
  }

  /** A button can disappear with its own action. The focus then moves to the panel, not to the top of the page. */
  function keepFocus(content: HTMLElement): () => void {
    let focused: Element | null = null;
    content.addEventListener("focusin", () => (focused = document.activeElement));
    const observer = new MutationObserver(() => {
      if (focused?.isConnected === false && document.activeElement === document.body) content.focus();
    });
    observer.observe(content, { childList: true, subtree: true });
    return () => observer.disconnect();
  }
</script>

<aside aria-label="Side panel">
  <header>
    <div class="back" {@attach focusWhenShown}><Button onclick={onback}>Back</Button></div>
    <IconButton icon="bridge" label="Bridge is not built yet" disabled />
    <h2><Icon name="inspector" />Inspector</h2>
    <IconButton icon="terminal" label="Terminal is not built yet" disabled />
    <IconButton icon="folder" label="Files is not built yet" disabled />
    <IconButton icon="browser" label="Browser is not built yet" disabled />
  </header>
  <div class="content" tabindex="-1" {@attach keepFocus}>{@render inspector()}</div>
</aside>

<style>
  aside {
    display: flex;
    flex: none;
    flex-direction: column;
    width: 365px;
    border-left: 1px solid var(--line-soft);
    background: var(--surface-nav);
  }

  header {
    display: flex;
    flex: none;
    align-items: center;
    gap: 6px;
    height: 72px;
    padding: 0 14px;
    border-bottom: 1px solid var(--line);
  }

  h2 {
    display: flex;
    align-items: center;
    gap: 6px;
    padding: 7px 8px;
    border-radius: var(--radius);
    background: var(--surface-raised);
    box-shadow: inset 0 -2px 0 var(--accent);
    font-size: var(--size-body);
    font-weight: 400;
  }

  .content {
    flex: 1;
    overflow-y: auto;
    padding: 24px 16px;
    outline-offset: -2px;
  }

  .back {
    display: none;
  }

  /* In a narrow window the panel replaces the list. `Workspace` hides the list at the same width. */
  @media (max-width: 1000px) {
    aside {
      flex: 1;
      width: auto;
      border-left: 0;
    }

    .back {
      display: block;
    }
  }
</style>
