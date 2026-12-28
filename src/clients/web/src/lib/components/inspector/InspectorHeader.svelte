<!-- @component The top of the Inspector: what is selected and its state. -->
<script lang="ts">
  import type { Snippet } from "svelte";
  import Kicker from "#lib/components/layout/Kicker.svelte";

  interface Props {
    kicker: string;
    title: string;
    detail: string;
    chips: Snippet;
  }

  let { kicker, title, detail, chips }: Props = $props();
</script>

<header>
  <Kicker text={kicker} />
  <h3>{title}</h3>
  <p>{detail}</p>
  <div>{@render chips()}</div>
</header>

<style>
  h3 {
    margin: 8px 0 2px;
    font-family: var(--font-serif);
    font-size: var(--size-title);
    font-weight: 400;
    line-height: 1.25;
  }

  p {
    overflow-wrap: anywhere;
    color: var(--text-muted);
    font-family: var(--font-mono);
    font-size: var(--size-label);
  }

  div {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin: 12px 0;
  }
</style>
