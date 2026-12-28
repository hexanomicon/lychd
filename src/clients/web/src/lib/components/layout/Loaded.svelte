<!--
  @component Shows its content once a resource has loaded, and offers a retry when loading fails.
  When loading it again fails, the last good content stays, with a warning that it may be old.
-->
<script lang="ts" generics="T">
  import type { Snippet } from "svelte";
  import Button from "#lib/components/controls/Button.svelte";
  import type { Resource } from "#lib/state/resource.svelte.ts";
  import StaleNotice from "./StaleNotice.svelte";

  interface Props {
    resource: Resource<T>;
    /** Whether a warning has only room for an icon. */
    compact?: boolean;
    children: Snippet<[T]>;
  }

  let { resource, compact, children }: Props = $props();
</script>

{#if resource.data !== undefined}
  <StaleNotice {resource} {compact} />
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
