<!-- @component Nexus › Sigils: what each named set of permissions allows, and who holds it. -->
<script lang="ts">
  import { untrack } from "svelte";
  import type { Sigil } from "#lib/api/access.ts";
  import { getApi } from "#lib/api/context.ts";
  import Button from "#lib/components/controls/Button.svelte";
  import Icon from "#lib/components/controls/Icon.svelte";
  import Loaded from "#lib/components/layout/Loaded.svelte";
  import Workspace from "#lib/components/layout/Workspace.svelte";
  import ListSection from "#lib/components/list/ListSection.svelte";
  import { getCodex } from "#lib/nexus/codex/codex.svelte.ts";
  import ReactorNotice from "#lib/nexus/codex/ReactorNotice.svelte";
  import { Resource } from "#lib/state/resource.svelte.ts";
  import { Selection } from "#lib/state/selection.svelte.ts";
  import { can } from "../permissions.ts";
  import SigilDialog from "./SigilDialog.svelte";
  import SigilInspector from "./SigilInspector.svelte";
  import SigilRow from "./SigilRow.svelte";

  let { open }: { open?: string } = $props();

  const columns = [{ label: "Permissions" }, { label: "Held by", secondary: true }, { label: "Status" }];

  const api = getApi();
  const codex = getCodex();
  const sigils = new Resource(() => {
    void codex.revision;
    return api.access.sigils();
  });
  const selection = new Selection(untrack(() => open));
  const selected = $derived(sigils.data?.find(({ id }) => id === selection.key));
  let creating = $state(false);
  const show = ({ id }: Sigil): void => selection.select(id);
</script>

<Workspace kicker="Local vessel · Access" title="Sigils" {selection}>
  <Loaded resource={sigils}>
    {#snippet children(all)}
      {@const custom = all.filter((sigil) => sigil.custom)}
      <ReactorNotice view="Sigils" />

      <ListSection title="Defaults" nameColumn="Sigil" {columns}>
        {#each all.filter((sigil) => !sigil.custom) as sigil (sigil.id)}
          <SigilRow {sigil} {selection} />
        {/each}
      </ListSection>

      <ListSection
        title="Custom"
        nameColumn="Sigil"
        {columns}
        empty={custom.length ? undefined : "No Sigil was created here yet."}
      >
        {#snippet aside()}
          {#if can(api.user, "manage-access")}
            <Button variant="primary" onclick={() => (creating = true)}><Icon name="plus" />New Sigil</Button>
          {/if}
        {/snippet}
        {#each custom as sigil (sigil.id)}
          <SigilRow {sigil} {selection} />
        {/each}
      </ListSection>
    {/snippet}
  </Loaded>

  {#snippet inspector()}
    {#if selected && sigils.data}
      <SigilInspector sigil={selected} sigils={sigils.data} onshow={show} />
    {:else}
      <p>Select a Sigil to see what it allows.</p>
    {/if}
  {/snippet}
</Workspace>

{#if creating && sigils.data}
  <SigilDialog sigils={sigils.data} onclose={() => (creating = false)} onshow={show} />
{/if}
