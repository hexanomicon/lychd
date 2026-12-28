<!-- @component The saved value under the active one, in a list row. -->
<script lang="ts">
  import { getCodex } from "./codex.svelte.ts";

  let { text }: { text: string } = $props();

  const codex = getCodex();
</script>

<small>{codex.writable ? "After a restart" : "Draft"}: {text}</small>

<style>
  small {
    display: block;
    color: var(--accent-text);
    font-size: var(--size-label);
  }
</style>
