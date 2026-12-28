<!--
  @component A modal dialog. The browser traps the focus, closes it on Escape and returns the focus afterwards.
  Close it with its `close` method, so that every way out ends in `onclose`.
-->
<script lang="ts">
  import type { Snippet } from "svelte";
  import IconButton from "#lib/components/controls/IconButton.svelte";

  interface Props {
    title: string;
    /** Whether the dialog can be closed now. While it cannot, Escape and the Close button do nothing. */
    closable?: boolean;
    /** Runs once the dialog has closed. Remove the dialog here. */
    onclose: () => void;
    children: Snippet;
    footer: Snippet;
  }

  let { title, closable = true, onclose, children, footer }: Props = $props();
  const id = $props.id();
  let element: HTMLDialogElement;

  export function close(): void {
    if (closable) element.close();
  }
</script>

<!-- Keys pressed in the dialog stay in it, so Escape does not also close the side panel behind it. -->
<dialog
  bind:this={element}
  aria-labelledby={id}
  closedby={closable ? "closerequest" : "none"}
  {onclose}
  oncancel={(event) => {
    // Browsers that do not know `closedby` still ask here before they close the dialog.
    if (!closable) event.preventDefault();
  }}
  onkeydown={(event) => event.stopPropagation()}
  {@attach (node) => node.showModal()}
>
  <header>
    <h2 {id}>{title}</h2>
    <IconButton icon="close" label="Close" disabled={!closable} onclick={close} />
  </header>
  <div class="body">{@render children()}</div>
  <footer>{@render footer()}</footer>
</dialog>

<style>
  dialog {
    width: min(640px, calc(100vw - 32px));
    max-height: calc(100dvh - 32px);
    margin: auto;
    border: 1px solid var(--line-strong);
    border-radius: var(--radius-large);
    background: var(--surface-dialog);
    box-shadow: 0 30px 80px rgb(0 0 0 / 55%);
    color: var(--text);
  }

  dialog[open] {
    display: flex;
    flex-direction: column;
  }

  dialog::backdrop {
    background: rgb(5 5 8 / 62%);
  }

  header,
  footer {
    display: flex;
    flex: none;
    align-items: center;
    gap: 10px;
    padding: 14px 20px;
  }

  header {
    justify-content: space-between;
    border-bottom: 1px solid var(--line);
  }

  h2 {
    overflow-wrap: anywhere;
    font-family: var(--font-serif);
    font-size: var(--size-heading);
    font-weight: 400;
  }

  .body {
    overflow-y: auto;
    padding: 16px 20px;
  }

  footer {
    justify-content: flex-end;
    border-top: 1px solid var(--line);
  }
</style>
