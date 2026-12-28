<!-- @component Everything Nexus knows about the selected path, and what can be done with it. -->
<script lang="ts">
  import type { PathEntry, PathsSnapshot, ShareRequest } from "#lib/api/paths.ts";
  import Button from "#lib/components/controls/Button.svelte";
  import Chip from "#lib/components/controls/Chip.svelte";
  import Notice from "#lib/components/controls/Notice.svelte";
  import BeforeAfter from "#lib/components/dialog/BeforeAfter.svelte";
  import InspectorActions from "#lib/components/inspector/InspectorActions.svelte";
  import InspectorHeader from "#lib/components/inspector/InspectorHeader.svelte";
  import InspectorSection from "#lib/components/inspector/InspectorSection.svelte";
  import KeyValue from "#lib/components/inspector/KeyValue.svelte";
  import { formatTimestamp } from "#lib/format.ts";
  import { getCodex } from "#lib/nexus/codex/codex.svelte.ts";
  import DiscardButton from "#lib/nexus/codex/DiscardButton.svelte";
  import ChangePathDialog from "./ChangePathDialog.svelte";
  import { isDirectory, rulesInForce } from "./rules.ts";
  import { accessText, explainRule, layerLabels, statusLabels } from "./wording.ts";

  let { entry, snapshot }: { entry: PathEntry; snapshot: PathsSnapshot } = $props();

  const codex = getCodex();
  const status = $derived(statusLabels[entry.status]);
  const kind = $derived(isDirectory(entry.path) ? "folder" : "file");
  const [allows, inherited] = $derived(explainRule(entry, rulesInForce(snapshot.entries)));
  const otherAccess = $derived(entry.access === "read-only" ? "read-write" : "read-only");
  /** The change being confirmed. Without an access, it ends the sharing. */
  let confirming = $state.raw<{ access?: ShareRequest["access"] }>();
</script>

<InspectorHeader
  kicker={entry.owner === "operator" ? `Operator ${kind}` : `LychD ${kind}`}
  title={entry.name}
  detail={entry.resolvedPath}
>
  {#snippet chips()}
    <Chip text={accessText[entry.access]} tone={entry.access === "closed" ? "red" : "violet"} />
    <Chip text={status.text} tone={status.tone} dot={entry.owner === "operator"} />
  {/snippet}
</InspectorHeader>

{#if entry.change}
  <InspectorSection title="Change">
    <BeforeAfter before={entry.change.before} after={entry.change.after} labels={["Active", "Draft"]} />
    <KeyValue label="Staged">{formatTimestamp(entry.change.stagedAt)}</KeyValue>
    <KeyValue label="Staged by">{entry.change.stagedBy}</KeyValue>
  </InspectorSection>
{/if}

<InspectorSection title="What it allows">
  {#if entry.warning}<Notice tone="amber"><p>{entry.warning}</p></Notice>{/if}
  <p>{allows?.text}</p>
  {#if inherited}<p class="note">{inherited.text}</p>{/if}
  {#if status.meaning}<p class="note">{status.meaning}</p>{/if}
  {#if entry.fixedReason}<p class="note">{entry.fixedReason}</p>{/if}
</InspectorSection>

<InspectorSection title="Enforcement">
  {#each snapshot.enforcement.layers as layer (layer.name)}
    {@const label = layerLabels[layer.state]}
    <KeyValue label={layer.name}><Chip text={label.text} tone={label.tone} dot /></KeyValue>
  {/each}
  <p class="note">Checked {formatTimestamp(snapshot.enforcement.checkedAt)}.</p>
</InspectorSection>

<InspectorSection title="Source">
  <KeyValue label="Setting">{entry.setting}</KeyValue>
  <KeyValue label="Loaded">{formatTimestamp(entry.loadedAt)}</KeyValue>
</InspectorSection>

<InspectorSection title="Used by">
  <KeyValue label="Mounted in">{entry.mountedIn.join(", ") || "None"}</KeyValue>
  {#each entry.usedBy as user (user)}<p>{user}</p>{/each}
</InspectorSection>

{#if entry.change}
  <InspectorActions>
    <DiscardButton change={entry.change} />
    <Button onclick={() => (codex.reviewing = true)}>Review draft</Button>
  </InspectorActions>
{:else if entry.owner === "operator"}
  <InspectorActions>
    {#if entry.status !== "missing"}
      <Button onclick={() => (confirming = { access: otherAccess })}>
        Make {accessText[otherAccess].toLowerCase()}
      </Button>
      <Button disabled title="The Files tab is not built yet">Open in Files</Button>
    {/if}
    <Button variant="danger" onclick={() => (confirming = {})}>Stop sharing</Button>
  </InspectorActions>
{/if}

{#if confirming}
  <ChangePathDialog
    {entry}
    entries={snapshot.entries}
    access={confirming.access}
    onclose={() => (confirming = undefined)}
  />
{/if}
