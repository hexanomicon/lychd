<!-- @component Several chips that wrap when space is short. -->
<script lang="ts">
  import Chip from "./Chip.svelte";
  import type { ChipTone } from "./chip.ts";

  let { labels, dot = false }: { labels: { text: string; tone?: ChipTone }[]; dot?: boolean } = $props();
</script>

<span>{#each labels as { text, tone } (text)}<Chip {text} {tone} {dot} />{/each}</span>

<style>
  span {
    display: inline-flex;
    flex-wrap: wrap;
    gap: 5px;
  }
</style>
