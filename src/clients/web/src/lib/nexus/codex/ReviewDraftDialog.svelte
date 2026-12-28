<!-- @component Every change in the draft, from all Nexus views. The host applies them together. -->
<script lang="ts">
  import Button from "#lib/components/controls/Button.svelte";
  import BeforeAfter from "#lib/components/dialog/BeforeAfter.svelte";
  import Dialog from "#lib/components/dialog/Dialog.svelte";
  import Loaded from "#lib/components/layout/Loaded.svelte";
  import { formatTimestamp } from "#lib/format.ts";
  import { getCodex } from "./codex.svelte.ts";
  import DiscardButton from "./DiscardButton.svelte";

  const codex = getCodex();
  let dialog: Dialog;
</script>

<Dialog bind:this={dialog} title="Review draft" onclose={() => (codex.reviewing = false)}>
  <Loaded resource={codex.status}>
    {#snippet children({ staged })}
      {#if staged.length}
        <p>
          Vessel keeps using the active Codex until the operator applies this draft on the host.
          {#if staged.some(({ reduces }) => reduces)}Access that a change takes away has already ended.{/if}
        </p>
        <ul>
          {#each staged as change (change.id)}
            <li aria-label={change.subject}>
              <h3>{change.subject}</h3>
              <p class="origin">{change.view} · staged {formatTimestamp(change.stagedAt)} by {change.stagedBy}</p>
              <BeforeAfter before={change.before} after={change.after} labels={["Active", "Draft"]} />
              <DiscardButton {change} />
            </li>
          {/each}
        </ul>
      {:else}
        <p>The draft is empty.</p>
      {/if}
    {/snippet}
  </Loaded>

  {#snippet footer()}<Button onclick={() => dialog.close()}>Done</Button>{/snippet}
</Dialog>

<style>
  ul {
    list-style: none;
  }

  li {
    display: grid;
    justify-items: start;
    gap: 8px;
    margin-top: 16px;
    padding-top: 16px;
    border-top: 1px solid var(--line);
  }

  li :global(dl) {
    width: 100%;
  }

  h3 {
    overflow-wrap: anywhere;
    font-family: var(--font-mono);
    font-size: var(--size-body);
  }

  .origin {
    color: var(--text-muted);
    font-size: var(--size-small);
  }
</style>
