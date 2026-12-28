<!-- @component Nexus › Paths: which paths Vessel and its jobs can open. -->
<script lang="ts">
  import { getApi } from "#lib/api/context.ts";
  import Button from "#lib/components/controls/Button.svelte";
  import Chip from "#lib/components/controls/Chip.svelte";
  import Icon from "#lib/components/controls/Icon.svelte";
  import Notice from "#lib/components/controls/Notice.svelte";
  import Loaded from "#lib/components/layout/Loaded.svelte";
  import StaleNotice from "#lib/components/layout/StaleNotice.svelte";
  import Workspace from "#lib/components/layout/Workspace.svelte";
  import ListSection from "#lib/components/list/ListSection.svelte";
  import { getCodex } from "#lib/nexus/codex/codex.svelte.ts";
  import { Resource } from "#lib/state/resource.svelte.ts";
  import { Selection } from "#lib/state/selection.svelte.ts";
  import PathInspector from "./PathInspector.svelte";
  import PathRow from "./PathRow.svelte";
  import SharePathDialog from "./SharePathDialog.svelte";
  import { enforcementLabels } from "./wording.ts";

  const columns = [{ label: "Access" }, { label: "Mounted in", secondary: true }, { label: "Status" }];

  const api = getApi();
  const codex = getCodex();
  const paths = new Resource(() => {
    void codex.revision;
    return api.paths.list();
  });
  const selection = new Selection();
  const selected = $derived(paths.data?.entries.find((entry) => entry.resolvedPath === selection.key));
  let sharing = $state(false);
</script>

<Workspace kicker="Local vessel · Sandbox" title="Paths" {selection}>
  <Loaded resource={paths}>
    {#snippet children({ entries, enforcement })}
      {@const state = enforcementLabels[enforcement.state]}
      {@const operatorPaths = entries.filter((entry) => entry.owner === "operator")}
      <p class="enforcement">Enforcement <Chip text={state.text} tone={state.tone} dot /></p>
      {#if codex.status.data?.reactor === "unreachable"}
        <Notice tone="amber">
          <p>
            <b>Reactor Unreachable.</b> Paths shows the last known state and cannot confirm that a change took effect.
          </p>
        </Notice>
      {/if}

      <ListSection
        title="Shared by the operator"
        nameColumn="Path"
        {columns}
        empty={operatorPaths.length ? undefined : "No path is shared yet."}
      >
        {#snippet aside()}
          <Button variant="primary" onclick={() => (sharing = true)}><Icon name="plus" />Share path</Button>
        {/snippet}
        {#each operatorPaths as entry (entry.resolvedPath)}
          <PathRow {entry} {selection} />
        {/each}
      </ListSection>

      <ListSection title="Kept by LychD" nameColumn="Path" {columns}>
        {#snippet aside()}<span>Set by LychD. Not editable here.</span>{/snippet}
        {#each entries.filter((entry) => entry.owner === "lychd") as entry (entry.resolvedPath)}
          <PathRow {entry} {selection} />
        {/each}
      </ListSection>
    {/snippet}
  </Loaded>

  {#snippet inspector()}
    <div class="covers-list"><StaleNotice resource={paths} /></div>
    {#if selected && paths.data}
      <PathInspector entry={selected} snapshot={paths.data} />
    {:else}
      <p>Select a path to see its details.</p>
    {/if}
  {/snippet}
</Workspace>

{#if sharing && paths.data}
  <SharePathDialog
    snapshot={paths.data}
    onclose={() => (sharing = false)}
    onshow={(entry) => selection.select(entry.resolvedPath)}
  />
{/if}

<style>
  .enforcement {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 14px;
  }

  /* `Workspace` hides the list at this width while the Inspector is open, and the list's own warning with it. */
  .covers-list {
    display: none;
  }

  @media (max-width: 1000px) {
    .covers-list {
      display: block;
    }
  }
</style>
