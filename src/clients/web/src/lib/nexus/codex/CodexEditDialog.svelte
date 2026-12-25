<!--
  @component The dialog for every Nexus edit. It stages or saves the change, depending on the Codex mode.
  A failed save keeps the dialog open with everything the user entered.
-->
<script lang="ts">
  import type { Snippet } from "svelte";
  import Button from "#lib/components/controls/Button.svelte";
  import Icon from "#lib/components/controls/Icon.svelte";
  import Notice from "#lib/components/controls/Notice.svelte";
  import Dialog from "#lib/components/dialog/Dialog.svelte";
  import type { Edit } from "#lib/state/edit.svelte.ts";
  import { getCodex } from "./codex.svelte.ts";

  interface Props {
    title: string;
    edit: Pick<Edit<unknown>, "saving" | "error" | "submit">;
    /** Whether the change can be saved as it is. */
    ready?: boolean;
    /** Whether the change takes something away. */
    removes?: boolean;
    /** Whether the change takes effect as it is saved: later, now, or only the part that takes something away. */
    effect?: "later" | "now" | "both";
    /** The text of the button. It names a change that is more than a saved edit. */
    action?: string;
    onclose: () => void;
    children: Snippet;
  }

  let { title, edit, ready = true, removes = false, effect = "later", action, onclose, children }: Props = $props();

  const codex = getCodex();
  const formId = $props.id();
  const locked = $derived(!codex.writable);
  const label = $derived(
    action ?? (locked && effect === "later" ? `Stage ${removes ? "removal" : "change"}` : "Save"),
  );
  const note = $derived.by(() => {
    if (effect === "now") return "This takes effect now.";
    if (effect === "both") return `Removals take effect now. Additions wait for ${locked ? "the host" : "a restart"}.`;
    if (locked) return "The Codex is locked, so this change is staged.";
    return `The Codex is writable, so this change is saved.${codex.waitsUntil ? " It waits for a restart." : ""}`;
  });
  let dialog: Dialog;

  export function close(): void {
    dialog.close();
  }

  async function submit(event: SubmitEvent): Promise<void> {
    event.preventDefault();
    if (ready && (await edit.submit())) {
      codex.changed();
      close();
    }
  }
</script>

<Dialog bind:this={dialog} {title} {onclose}>
  <form id={formId} novalidate onsubmit={submit}>
    {@render children()}
    {#if edit.error}
      <Notice tone="red"><p>{edit.error} Your change is still here, so you can try again.</p></Notice>
    {/if}
  </form>

  {#snippet footer()}
    <p class={locked ? "locked" : "writable"}>
      <Icon name={effect !== "later" ? "info" : locked ? "clock" : "warning"} />
      {note}
    </p>
    <Button onclick={close}>Cancel</Button>
    <Button type="submit" form={formId} variant={removes ? "danger" : "primary"} disabled={!ready}>
      {edit.saving ? "Saving…" : label}
    </Button>
  {/snippet}
</Dialog>

<style>
  form {
    display: grid;
    gap: 14px;
  }

  .locked,
  .writable {
    display: flex;
    flex: 1;
    align-items: center;
    gap: 7px;
    color: var(--text-muted);
    font-size: var(--size-small);
  }

  .locked :global(svg) {
    color: var(--blue);
  }

  .writable :global(svg) {
    color: var(--amber);
  }
</style>
