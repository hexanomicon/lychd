<!-- @component A titled block in the Inspector. -->
<script lang="ts">
  import type { Snippet } from "svelte";

  interface Props {
    title: string;
    /** Scroll a long list. Dragging its edge makes it taller. */
    scrolls?: boolean;
    children: Snippet;
  }

  let { title, scrolls = false, children }: Props = $props();
</script>

<section>
  <h4 class="caption">{title}</h4>
  <div class={{ scrolls }}>{@render children()}</div>
</section>

<style>
  section {
    padding: 13px 0;
    border-top: 1px solid var(--line);
  }

  h4 {
    margin-bottom: 6px;
  }

  .scrolls {
    max-height: 45vh;
    overflow-y: auto;
    padding-bottom: 12px;
    resize: vertical;
  }

  /* Dragging the edge sets a height on the element, which then replaces the limit above. */
  .scrolls:global([style*="height"]) {
    max-height: none;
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
