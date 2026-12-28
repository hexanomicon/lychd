<!-- @component A label with its value at the end of the line. -->
<script lang="ts">
  import type { Snippet } from "svelte";

  let { label, children }: { label: string; children: Snippet } = $props();
</script>

<div><span>{label}</span><span class="value">{@render children()}</span></div>

<style>
  div {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: 4px 0;
  }

  .value {
    text-align: right;
  }
</style>
