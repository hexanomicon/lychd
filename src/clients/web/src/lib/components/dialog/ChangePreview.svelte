<!-- @component Says in plain words what a change will do, before it is saved. -->
<script lang="ts">
  import Icon from "#lib/components/controls/Icon.svelte";
  import type { PreviewLine } from "./change-preview.ts";

  let { title = "After this change", lines }: { title?: string; lines: PreviewLine[] } = $props();

  const icons = { good: "check", info: "info", warning: "warning" } as const;
</script>

<section aria-label={title}>
  <h3 class="caption">{title}</h3>
  <ul>
    {#each lines as { tone, text } (text)}
      <li class={tone}><Icon name={icons[tone]} /><span>{text}</span></li>
    {/each}
  </ul>
</section>

<style>
  h3 {
    margin-bottom: 7px;
  }

  ul {
    padding: 9px 13px;
    border: 1px solid var(--line);
    border-radius: var(--radius);
    background: var(--surface-nav);
    list-style: none;
  }

  li {
    display: flex;
    gap: 9px;
    padding: 2px 0;
    color: var(--text-muted);
  }

  li :global(svg) {
    margin-top: 2px;
  }

  li span {
    overflow-wrap: anywhere;
    color: var(--text);
  }

  .good {
    color: var(--green);
  }

  .warning {
    color: var(--amber);
  }
</style>
