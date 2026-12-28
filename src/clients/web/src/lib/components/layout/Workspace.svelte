<!-- @component The page area of a view: its title and content, with the right panel beside it. -->
<script lang="ts">
  import type { Snippet } from "svelte";
  import IconButton from "#lib/components/controls/IconButton.svelte";
  import type { Selection } from "#lib/state/selection.svelte.ts";
  import Kicker from "./Kicker.svelte";
  import SidePanel from "./SidePanel.svelte";

  interface Props {
    kicker: string;
    title: string;
    /** Buttons beside the title. */
    actions?: Snippet;
    selection: Selection;
    children: Snippet;
    inspector: Snippet;
  }

  let { kicker, title, actions, selection, children, inspector }: Props = $props();

  function closeOnEscape(event: KeyboardEvent): void {
    if (event.key === "Escape" && selection.panelOpen) void selection.close();
  }
</script>

<svelte:window onkeydown={closeOnEscape} />

<main class={{ beside: selection.panelOpen }}>
  <div class="toggle">
    <IconButton
      icon={selection.panelOpen ? "expand" : "collapse"}
      label={selection.panelOpen ? "Hide side panel" : "Show side panel"}
      aria-expanded={selection.panelOpen}
      onclick={() => (selection.panelOpen = !selection.panelOpen)}
    />
  </div>
  <Kicker text={kicker} />
  <header>
    <h1>{title}</h1>
    {@render actions?.()}
  </header>
  {@render children()}
</main>
{#if selection.panelOpen}<SidePanel {inspector} onback={() => selection.close()} />{/if}

<style>
  main {
    position: relative;
    flex: 1;
    min-width: 0;
    overflow-y: auto;
    padding: 50px clamp(24px, 4vw, 75px);
  }

  .beside {
    padding-inline: 38px;
  }

  .toggle {
    position: absolute;
    top: 22px;
    right: 14px;
  }

  header {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 6px 14px;
    margin: 6px 0 12px;
  }

  h1 {
    font-family: var(--font-serif);
    font-size: var(--size-display);
    font-weight: 400;
    letter-spacing: -0.5px;
    line-height: 1.2;
  }

  @media (max-width: 1000px) {
    .beside {
      display: none;
    }
  }
</style>
