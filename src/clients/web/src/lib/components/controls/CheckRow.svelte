<!-- @component A checkbox with a short explanation. Its children appear below it once it is chosen. -->
<script lang="ts">
  import type { Snippet } from "svelte";

  interface Props {
    label: string;
    description?: string;
    checked: boolean;
    /** Why the choice cannot be changed. */
    fixedReason?: string;
    /** Marks the row at its end, such as with a chip. */
    mark?: Snippet;
    children?: Snippet;
  }

  let { label, description, checked = $bindable(), fixedReason, mark, children }: Props = $props();
</script>

<div class={["row", { checked }]}>
  <label>
    <input type="checkbox" disabled={!!fixedReason} bind:checked />
    <span>
      <b>{label}</b> {#if description}<small>{description}</small>{/if}
      {#if fixedReason}<small class="reason">{fixedReason}</small>{/if}
    </span>
    {#if mark}<span class="mark">{@render mark()}</span>{/if}
  </label>
  {#if checked && children}<div class="more">{@render children()}</div>{/if}
</div>

<style>
  .row {
    padding: 9px 12px;
    border-bottom: 1px solid var(--line-soft);
  }

  .row:last-child {
    border-bottom: 0;
  }

  .checked {
    background: var(--accent-bg);
  }

  label {
    display: flex;
    gap: 10px;
    cursor: pointer;
  }

  label:has(:disabled) {
    cursor: not-allowed;
  }

  :disabled + span b,
  :disabled + span {
    color: var(--text-muted);
  }

  input {
    flex: none;
    width: 14px;
    height: 14px;
    margin-top: 3px;
    accent-color: var(--accent);
  }

  small {
    display: block;
    color: var(--text-muted);
    font-size: var(--size-small);
  }

  .mark {
    margin-left: auto;
  }

  .reason {
    color: var(--amber);
  }

  .more {
    display: grid;
    gap: 8px;
    padding: 8px 0 2px 24px;
  }
</style>
