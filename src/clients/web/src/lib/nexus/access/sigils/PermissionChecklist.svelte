<!-- @component Chooses what a Sigil allows, by Altar area. It marks what the edit adds and removes. -->
<script lang="ts">
  import { untrack } from "svelte";
  import type { Access, Permission, Scope, Versions } from "#lib/api/access.ts";
  import { getApi } from "#lib/api/context.ts";
  import CheckRow from "#lib/components/controls/CheckRow.svelte";
  import Chip from "#lib/components/controls/Chip.svelte";
  import Notice from "#lib/components/controls/Notice.svelte";
  import Fold from "#lib/components/inspector/Fold.svelte";
  import { Resource } from "#lib/state/resource.svelte.ts";
  import { areas } from "../permissions.ts";
  import { refusePermission } from "../rules.ts";
  import { markOf } from "../wording.ts";
  import ScopePicker from "./ScopePicker.svelte";

  interface Props {
    access: Access;
    /** What the Sigil allows without this edit. It is empty for a new one. */
    held?: Versions<Access>;
    /** What the edit started from, to mark the difference. A new Sigil has no marks. */
    original?: Access;
  }

  let { access = $bindable(), held = {}, original }: Props = $props();

  const api = getApi();
  const items = new Resource(() => api.access.items());
  const start = untrack(() => access);

  /** What a permission covers when it is checked: the same as before, or as much as the acting user may give. */
  const startingScope = (id: Permission): Scope =>
    original?.[id] ?? (api.user.owner ? "all" : (api.user.access[id] ?? "all"));

  function choose(id: Permission, scope: Scope | undefined): void {
    const { [id]: _, ...others } = access;
    access = scope ? { ...others, [id]: scope } : others;
  }
</script>

<fieldset>
  <legend class="caption">Permissions</legend>
  <div class="list">
    {#each areas as { name, icon, permissions } (name)}
      {@const chosen = permissions.filter(({ id }) => access[id]).length}
      <Fold {icon} title={name} note="{chosen} of {permissions.length}" open={permissions.some(({ id }) => start[id])}>
        {#each permissions as { id, label, items: kind } (id)}
          {@const scope = access[id]}
          {@const refusal = refusePermission(id, scope ?? startingScope(id), held, api.user)}
          {@const change = original && markOf(original[id], scope)}
          {#snippet mark()}{#if change}<Chip {...change} />{/if}{/snippet}
          {#snippet details()}
            {#if kind && scope}
              <ScopePicker
                {label}
                {kind}
                items={items.data?.[kind] ?? []}
                bind:scope={() => scope, (next) => choose(id, next)}
              />
            {/if}
            {#if refusal}<Notice tone="red"><p>{refusal}</p></Notice>{/if}
          {/snippet}
          <CheckRow
            {label}
            fixedReason={scope ? undefined : refusal}
            {mark}
            children={kind || refusal ? details : undefined}
            bind:checked={() => !!scope, (checked) => choose(id, checked ? startingScope(id) : undefined)}
          />
        {/each}
      </Fold>
    {/each}
  </div>
</fieldset>

<style>
  fieldset {
    min-width: 0;
    border: 0;
  }

  legend {
    margin-bottom: 7px;
  }

  .list {
    padding: 6px 12px;
    border: 1px solid var(--line);
    border-radius: var(--radius);
    background: var(--surface-card);
  }
</style>
