<!-- @component One path in the Paths list. -->
<script lang="ts">
  import type { PathEntry } from "#lib/api/paths.ts";
  import Chip from "#lib/components/controls/Chip.svelte";
  import type { IconName } from "#lib/components/controls/icons.ts";
  import ListRow from "#lib/components/list/ListRow.svelte";
  import type { Selection } from "#lib/state/selection.svelte.ts";
  import { isDirectory } from "./rules.ts";
  import { accessText, statusLabels } from "./wording.ts";

  let { entry, selection }: { entry: PathEntry; selection: Selection } = $props();

  const status = $derived(statusLabels[entry.status]);
  const icon = $derived.by((): IconName => {
    if (entry.access === "closed") return "lock";
    if (entry.owner === "lychd") return "folderManaged";
    return isDirectory(entry.path) ? "folder" : "file";
  });
</script>

<ListRow
  {icon}
  name={entry.name}
  detail={entry.mountPath ? `${entry.path} → ${entry.mountPath}` : entry.path}
  selected={selection.key === entry.resolvedPath}
  struck={entry.status === "removal-staged"}
  onselect={(row) => selection.select(entry.resolvedPath, row)}
>
  <td>
    {#if entry.access === "closed"}
      <Chip text={accessText.closed} tone="red" />
    {:else if entry.warning}
      <Chip text={accessText[entry.access]} tone="amber" dot />
    {:else}
      {accessText[entry.access]}
    {/if}
    {#if entry.stagedAccess && entry.stagedAccess !== entry.access}
      <small>Draft: {accessText[entry.stagedAccess]}</small>
    {/if}
  </td>
  <td class="secondary">{entry.mountedIn.join(", ") || "None"}</td>
  <td><Chip text={status.text} tone={status.tone} dot={entry.owner === "operator"} /></td>
</ListRow>

<style>
  small {
    display: block;
    color: var(--accent-text);
    font-size: var(--size-label);
  }
</style>
