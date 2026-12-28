<!--
  @component The dialog for every Nexus edit. It stages or saves the change, depending on the Codex mode.
  A failed save keeps the dialog open with everything the user entered. Nothing can be saved while the mode is unknown.
  The dialog stays open while it saves, because a request that was sent cannot be taken back.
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
  // The host may have switched the mode since the last answer, so a failed reload makes it unknown again.
  const mode = $derived(codex.status.failed ? undefined : codex.status.data?.mode);
  const label = $derived(
    action ?? (mode === "locked" && effect === "later" ? `Stage ${removes ? "removal" : "change"}` : "Save"),
  );
  const note = $derived.by(() => {
    if (!mode) return codex.status.failed ? "" : "Checking the Codex mode…";
    if (effect === "now") return "This takes effect now.";
    if (effect === "both") {
      return `Removals take effect now. Additions wait for ${mode === "locked" ? "the host" : "a restart"}.`;
    }
    if (mode === "locked") return "The Codex is locked, so this change is staged.";
    return `The Codex is writable, so this change is saved.${codex.waitsUntil ? " It waits for a restart." : ""}`;
  });
  let dialog: Dialog | undefined;

  export function close(): void {
    // Leaving the view removes the dialog, even while a save is still running.
    dialog?.close();
  }

  async function submit(event: SubmitEvent): Promise<void> {
    event.preventDefault();
    if (ready && mode && (await edit.submit())) {
      codex.changed();
      close();
    }
  }
</script>

<Dialog bind:this={dialog} {title} closable={!edit.saving} {onclose}>
  <form id={formId} novalidate onsubmit={submit}>
    {@render children()}
    {#if edit.error}
      <Notice tone="red"><p>{edit.error} Your change is still here, so you can try again.</p></Notice>
    {/if}
    {#if codex.status.failed}
      <Notice tone="red">
        <p>The Codex mode could not be loaded, so this change cannot be saved yet.</p>
        <Button onclick={() => codex.status.refresh()}>Try again</Button>
      </Notice>
    {/if}
  </form>

  {#snippet footer()}
    <p class={["outcome", mode]}>
      {#if mode}<Icon name={effect !== "later" ? "info" : mode === "locked" ? "clock" : "warning"} />{/if}
      {note}
    </p>
    <Button disabled={edit.saving} onclick={close}>Cancel</Button>
    <Button type="submit" form={formId} variant={removes ? "danger" : "primary"} disabled={!ready || !mode}>
      {edit.saving ? "Saving…" : label}
    </Button>
  {/snippet}
</Dialog>

<style>
  form {
    display: grid;
    gap: 14px;
  }

  .outcome {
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
