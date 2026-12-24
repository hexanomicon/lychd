<!-- @component A titled block in the Inspector. -->
<script lang="ts">
  import type { Snippet } from "svelte";

  let { title, children }: { title: string; children: Snippet } = $props();
</script>

<section>
  <h4 class="caption">{title}</h4>
  {@render children()}
</section>

<style>
  section {
    padding: 13px 0;
    border-top: 1px solid var(--line);
  }

  h4 {
    margin-bottom: 6px;
  }

  section :global([role="note"]) {
    margin-bottom: 10px;
  }

  section :global(.note) {
    margin-top: 6px;
    color: var(--text-muted);
    font-size: var(--size-small);
  }
</style>
