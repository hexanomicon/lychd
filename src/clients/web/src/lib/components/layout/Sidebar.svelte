<!-- @component A navigation column that collapses to its icons. -->
<script lang="ts">
  import type { Snippet } from "svelte";
  import IconButton from "#lib/components/controls/IconButton.svelte";

  interface Props {
    /** Names the column for screen readers and its collapse button. */
    label: string;
    /** Width while expanded, as a CSS length. */
    width: string;
    header: Snippet;
    children: Snippet<[collapsed: boolean]>;
    footer?: Snippet<[collapsed: boolean]>;
  }

  let { label, width, header, children, footer }: Props = $props();
  let windowWidth = $state(Infinity);
  const narrowWindow = $derived(windowWidth <= 1300);
  // Starts collapsed in a narrow window. The button overrides it until the window crosses that width.
  let collapsed = $derived(narrowWindow);
</script>

<svelte:window bind:innerWidth={windowWidth} />

<nav aria-label={label} style:width={collapsed ? "57px" : width}>
  <header class:collapsed>
    {#if !collapsed}{@render header()}{/if}
    <IconButton
      icon={collapsed ? "expand" : "collapse"}
      label={collapsed ? `Expand ${label} navigation` : `Collapse ${label} navigation`}
      aria-expanded={!collapsed}
      onclick={() => (collapsed = !collapsed)}
    />
  </header>
  <div class="body">{@render children(collapsed)}</div>
  {#if footer}<footer>{@render footer(collapsed)}</footer>{/if}
</nav>

<style>
  nav {
    display: flex;
    flex: none;
    flex-direction: column;
    border-right: 1px solid var(--line-soft);
    background: var(--surface-nav);
  }

  header {
    display: flex;
    flex: none;
    align-items: center;
    justify-content: space-between;
    height: 72px;
    padding: 0 8px 0 14px;
  }

  header.collapsed {
    justify-content: center;
    padding: 0;
  }

  .body {
    flex: 1;
    overflow-y: auto;
    padding: 8px 10px;
  }

  footer {
    margin: 0 10px;
    padding: 12px 0;
    border-top: 1px solid var(--line);
  }
</style>
