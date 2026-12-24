<!-- @component A message that needs attention. Red ones are announced to screen readers at once. -->
<script lang="ts">
  import type { Snippet } from "svelte";
  import Icon from "./Icon.svelte";

  let { tone, children }: { tone: "amber" | "red"; children: Snippet } = $props();
</script>

<div class={tone} role={tone === "red" ? "alert" : "note"}>
  <Icon name="warning" />
  <div class="text">{@render children()}</div>
</div>

<style>
  div {
    display: flex;
    gap: 10px;
    padding: 11px 13px;
    border: 1px solid;
    border-radius: var(--radius);
  }

  .text {
    display: grid;
    flex: 1;
    justify-items: start;
    gap: 8px;
    padding: 0;
    border: 0;
    color: var(--text);
  }

  .amber {
    border-color: var(--amber-line);
    background: var(--amber-bg);
    color: var(--amber);
  }

  .red {
    border-color: var(--red-line);
    background: var(--red-bg);
    color: var(--red);
  }
</style>
