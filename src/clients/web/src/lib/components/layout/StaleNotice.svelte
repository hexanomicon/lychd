<!-- @component Warns that a resource still shows its last good value, because loading it again failed. -->
<script lang="ts">
  import Button from "#lib/components/controls/Button.svelte";
  import IconButton from "#lib/components/controls/IconButton.svelte";
  import Notice from "#lib/components/controls/Notice.svelte";
  import type { Resource } from "#lib/state/resource.svelte.ts";

  interface Props {
    resource: Pick<Resource<unknown>, "data" | "failed" | "refresh">;
    /** Whether there is only room for an icon. */
    compact?: boolean;
  }

  let { resource, compact = false }: Props = $props();

  const message = "This could not be loaded again, so it may be out of date.";
</script>

{#if resource.failed && resource.data !== undefined}
  {#if compact}
    <div class="compact" role="alert">
      <IconButton icon="warning" label={`${message} Try again`} onclick={() => resource.refresh()} />
    </div>
  {:else}
    <div>
      <Notice tone="red">
        <p>{message}</p>
        <Button onclick={() => resource.refresh()}>Try again</Button>
      </Notice>
    </div>
  {/if}
{/if}

<style>
  div {
    margin-bottom: 14px;
  }

  .compact {
    display: grid;
    justify-items: center;
    margin-bottom: 0;
  }

  .compact :global(button) {
    color: var(--red);
  }
</style>
