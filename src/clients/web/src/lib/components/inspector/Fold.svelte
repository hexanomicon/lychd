<!-- @component A heading that folds its content away. -->
<script lang="ts">
  import type { Snippet } from "svelte";
  import Icon from "#lib/components/controls/Icon.svelte";
  import type { IconName } from "#lib/components/controls/icons.ts";

  interface Props {
    icon: IconName;
    title: string;
    note: string;
    /** Whether it starts unfolded. */
    open?: boolean;
    children: Snippet;
  }

  let { icon, title, note, open = false, children }: Props = $props();
</script>

<details {open}>
  <summary><Icon name={icon} />{title}<small>{note}</small><span class="mark"><Icon name="chevron" /></span></summary>
  <div>{@render children()}</div>
</details>

<style>
  summary {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 4px 0;
    cursor: pointer;
    list-style: none;
  }

  summary > :global(svg) {
    color: var(--accent-text);
  }

  small {
    margin-left: auto;
    color: var(--text-muted);
    font-size: var(--size-small);
  }

  .mark {
    display: grid;
    color: var(--text-dim);
  }

  details[open] .mark {
    rotate: 90deg;
  }

  div {
    padding: 2px 0 8px 24px;
  }
</style>
