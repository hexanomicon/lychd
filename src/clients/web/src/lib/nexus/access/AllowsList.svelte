<!-- @component What an access allows, by Altar area. Named items follow the permission they limit. -->
<script lang="ts">
  import type { Access } from "#lib/api/access.ts";
  import Fold from "#lib/components/inspector/Fold.svelte";
  import { areas } from "./permissions.ts";

  let { access, empty = "Nothing" }: { access: Access; empty?: string } = $props();

  const allowed = $derived(
    areas
      .map((area) => ({ ...area, permissions: area.permissions.filter(({ id }) => access[id]) }))
      .filter(({ permissions }) => permissions.length > 0),
  );
</script>

{#each allowed as { name, icon, permissions } (name)}
  <Fold {icon} title={name} note={String(permissions.length)}>
    <ul>
      {#each permissions as { id, label } (id)}
        {@const scope = access[id]}
        <li>
          {label}
          {#if Array.isArray(scope)}<ul>{#each scope as item (item)}<li class="item">{item}</li>{/each}</ul>{/if}
        </li>
      {/each}
    </ul>
  </Fold>
{:else}
  <p>{empty}</p>
{/each}

<style>
  ul {
    list-style: none;
  }

  li {
    padding: 2px 0;
  }

  .item {
    padding-left: 14px;
    color: var(--text-muted);
  }
</style>
