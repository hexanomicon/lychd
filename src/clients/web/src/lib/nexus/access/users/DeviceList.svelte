<!-- @component The devices a user is signed in on. Signing one out ends only its session. -->
<script lang="ts">
  import type { Device } from "#lib/api/access.ts";
  import { getApi } from "#lib/api/context.ts";
  import ActionButton from "#lib/components/controls/ActionButton.svelte";
  import Chip from "#lib/components/controls/Chip.svelte";
  import Icon from "#lib/components/controls/Icon.svelte";
  import type { IconName } from "#lib/components/controls/icons.ts";
  import { formatLastSeen } from "#lib/format.ts";
  import { getCodex } from "#lib/nexus/codex/codex.svelte.ts";

  let { userId, devices }: { userId: string; devices: Device[] } = $props();

  const api = getApi();
  const codex = getCodex();

  const icons: Record<Device["kind"], IconName> = { computer: "laptop", phone: "phone" };
</script>

{#if devices.length}
  <ul>
    {#each devices as { id, name, kind, via, lastSeen, current } (id)}
      <li>
        <Icon name={icons[kind]} />
        <div>{name}<small>{via} · {formatLastSeen(lastSeen)}</small></div>
        {#if current}
          <Chip text="This device" />
        {:else}
          <ActionButton
            aria-label="Sign out {name}"
            action={() => codex.run(() => api.access.signOut(userId, id))}
          >
            Sign out
          </ActionButton>
        {/if}
      </li>
    {/each}
  </ul>
{:else}
  <p>No device</p>
{/if}

<style>
  ul {
    list-style: none;
  }

  li {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 6px 10px;
    padding: 4px 0;
  }

  li > :global(svg) {
    color: var(--text-muted);
  }

  div {
    flex: 1;
  }

  small {
    display: block;
    color: var(--text-muted);
    font-size: var(--size-small);
  }
</style>
