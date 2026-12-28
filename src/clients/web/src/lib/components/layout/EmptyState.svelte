<!-- @component Fills a list that is still empty: what it means, and what to do next. -->
<script lang="ts">
  import type { Snippet } from "svelte";
  import Icon from "#lib/components/controls/Icon.svelte";
  import type { IconName } from "#lib/components/controls/icons.ts";

  interface Props {
    icon: IconName;
    title: string;
    /** The text, and the buttons below it. */
    children: Snippet;
    actions: Snippet;
  }

  let { icon, title, children, actions }: Props = $props();
</script>

<section>
  <Icon name={icon} />
  <h2>{title}</h2>
  <p>{@render children()}</p>
  <div>{@render actions()}</div>
</section>

<style>
  section {
    display: grid;
    justify-items: center;
    gap: 12px;
    margin-top: 26px;
    padding: 34px 24px;
    border: 1px dashed var(--line-strong);
    border-radius: var(--radius);
    background: var(--surface-card);
    text-align: center;
  }

  section > :global(svg) {
    width: 26px;
    height: 26px;
    color: var(--accent-text);
  }

  h2 {
    font-family: var(--font-serif);
    font-size: 26px;
    font-weight: 400;
  }

  p {
    max-width: 560px;
    color: var(--text-muted);
  }

  div {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 10px;
  }
</style>
