<!-- @component The Codex mode, the snapshot time and the draft, shown under the Nexus navigation. -->
<script lang="ts">
  import Button from "#lib/components/controls/Button.svelte";
  import Chip from "#lib/components/controls/Chip.svelte";
  import IconButton from "#lib/components/controls/IconButton.svelte";
  import KeyValue from "#lib/components/inspector/KeyValue.svelte";
  import Loaded from "#lib/components/layout/Loaded.svelte";
  import { formatTimestamp } from "#lib/format.ts";
  import { getCodex } from "./codex.svelte.ts";

  let { collapsed }: { collapsed: boolean } = $props();

  const codex = getCodex();
  const review = (): void => {
    codex.reviewing = true;
  };
</script>

<Loaded resource={codex.status} compact={collapsed}>
  {#snippet children({ mode, capturedAt, reactor, staged })}
    {@const locked = mode === "locked"}
    {#if collapsed}
      <div class="collapsed">
        <IconButton
          icon={locked ? "lock" : "warning"}
          label={`Codex ${locked ? "locked" : "writable"}, ${staged.length} staged. Review draft`}
          onclick={review}
        />
        {#if staged.length}<small aria-hidden="true">{staged.length}</small>{/if}
      </div>
    {:else}
      <KeyValue label="Codex">
        <Chip text={locked ? "Locked" : "Writable"} tone={locked ? "blue" : "amber"} dot />
      </KeyValue>
      {#if !locked}<p>Code running in Vessel can change these settings.</p>{/if}
      {#if reactor === "unreachable"}
        <KeyValue label="Reactor"><Chip text="Unreachable" tone="amber" dot /></KeyValue>
      {/if}
      <KeyValue label="Snapshot"><time datetime={capturedAt}>{formatTimestamp(capturedAt)}</time></KeyValue>
      <KeyValue label="Staged changes">{staged.length}</KeyValue>
      {#if staged.length}<Button onclick={review}>Review draft</Button>{/if}
    {/if}
  {/snippet}
</Loaded>

<style>
  .collapsed {
    display: grid;
    justify-items: center;
  }

  small {
    color: var(--accent-text);
    font-weight: 600;
  }

  p {
    color: var(--amber);
    font-size: var(--size-small);
  }

  time {
    color: var(--text-muted);
    font-family: var(--font-mono);
    font-size: var(--size-label);
  }
</style>
