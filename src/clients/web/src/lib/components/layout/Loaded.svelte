<!-- @component Shows its content once a resource has loaded, and offers a retry when loading fails. -->
<script lang="ts" generics="T">
  import type { Snippet } from "svelte";
  import Button from "#lib/components/controls/Button.svelte";
  import type { Resource } from "#lib/state/resource.svelte.ts";

  let { resource, children }: { resource: Resource<T>; children: Snippet<[T]> } = $props();
</script>

{#if resource.data !== undefined}
  {@render children(resource.data)}
{:else if resource.failed}
  <div role="alert">
    <p>This could not be loaded.</p>
    <Button onclick={() => resource.refresh()}>Try again</Button>
  </div>
{:else}
  <p role="status">Loading…</p>
{/if}

<style>
  div {
    display: grid;
    justify-items: start;
    gap: 10px;
  }

  p {
    color: var(--text-muted);
  }
</style>
