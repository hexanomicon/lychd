<!-- @component A label with its value at the end of the line. -->
<script lang="ts">
  import type { Snippet } from "svelte";

  interface Props {
    label: string;
    /** Turns the label into a link. */
    href?: string;
    children: Snippet;
  }

  let { label, href, children }: Props = $props();
</script>

<div>
  {#if href}<a {href}>{label}</a>{:else}<span>{label}</span>{/if}
  <span class="value">{@render children()}</span>
</div>

<style>
  div {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: 4px 0;
  }

  a {
    color: var(--accent-text);
  }

  a:hover {
    text-decoration: underline;
  }

  .value {
    text-align: right;
  }
</style>
