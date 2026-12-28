<!-- @component Browses the host's folders and picks one entry. It marks what is already shared and what LychD keeps. -->
<script lang="ts">
  import { getApi } from "#lib/api/context.ts";
  import type { FolderEntry, PathEntry, PathsSnapshot } from "#lib/api/paths.ts";
  import Chip from "#lib/components/controls/Chip.svelte";
  import Icon from "#lib/components/controls/Icon.svelte";
  import IconButton from "#lib/components/controls/IconButton.svelte";
  import { Resource } from "#lib/state/resource.svelte.ts";
  import { rulesAfterDraft, samePath, shortenHome } from "./rules.ts";
  import { accessText } from "./wording.ts";

  interface Props {
    /** Absolute path of the open folder. */
    folder: string;
    /** Absolute path of the picked entry. */
    selected: string;
    snapshot: PathsSnapshot;
    onpick: (entry: FolderEntry) => void;
  }

  let { folder = $bindable(), selected, snapshot, onpick }: Props = $props();

  const api = getApi();
  let hidden = $state(false);
  // Null means that the folder does not exist, so it stays apart from undefined, which means loading.
  const listing = new Resource(async () => (await api.paths.browse(folder, hidden)) ?? null);
  const rules = $derived(rulesAfterDraft(snapshot.entries));

  function tag({ owner, access }: PathEntry): string {
    if (access === "closed") return accessText.closed;
    return `${owner === "lychd" ? "Built in" : "Shared"} · ${accessText[access]}`;
  }
</script>

<div class="picker" role="group" aria-label="Browse the host">
  <header>
    <IconButton
      icon="up"
      label="Open the parent folder"
      disabled={!listing.data?.parent}
      onclick={() => (folder = listing.data?.parent ?? folder)}
    />
    <span class="folder">{shortenHome(folder, snapshot.home)}</span>
    <label><input type="checkbox" bind:checked={hidden} />Show hidden</label>
  </header>

  {#if listing.failed}
    <p>Folders cannot be listed right now. Type the full path instead.</p>
  {:else if listing.data === null}
    <p>This folder does not exist.</p>
  {:else if listing.data}
    <ul>
      {#each listing.data.entries as entry (entry.path)}
        {@const rule = rules.find(({ resolvedPath }) => samePath(resolvedPath, entry.path))}
        {@const picked = samePath(entry.path, selected)}
        <li class={{ picked }}>
          <button type="button" aria-pressed={picked} disabled={rule?.owner === "lychd"} onclick={() => onpick(entry)}>
            <Icon name={rule?.access === "closed" ? "lock" : entry.kind} />
            {entry.name}
            {#if rule}<Chip text={tag(rule)} tone={rule.access === "closed" ? "red" : "neutral"} />{/if}
          </button>
          {#if entry.kind === "folder" && rule?.access !== "closed"}
            <IconButton icon="chevron" label={`Open ${entry.name}`} onclick={() => (folder = entry.path)} />
          {/if}
        </li>
      {:else}
        <li><p>This folder is empty.</p></li>
      {/each}
    </ul>
    {#if listing.data.truncated}<p>Only the first entries are listed. Type the full path to reach the others.</p>{/if}
  {:else}
    <p role="status">Loading…</p>
  {/if}
</div>

<style>
  .picker {
    border: 1px solid var(--line);
    border-radius: var(--radius);
  }

  header {
    display: flex;
    align-items: center;
    gap: 6px;
    padding: 4px 11px 4px 4px;
    border-bottom: 1px solid var(--line);
    background: var(--surface-nav);
  }

  .folder {
    flex: 1;
    overflow-wrap: anywhere;
    font-family: var(--font-mono);
    font-size: var(--size-small);
  }

  label {
    display: flex;
    align-items: center;
    gap: 6px;
    color: var(--text-muted);
    font-size: var(--size-small);
  }

  input {
    accent-color: var(--accent);
  }

  ul {
    height: 176px;
    overflow-y: auto;
    list-style: none;
  }

  li {
    display: flex;
    align-items: center;
    padding-right: 4px;
    border-bottom: 1px solid var(--line-soft);
  }

  .picked {
    background: var(--accent-bg);
    box-shadow: inset 2px 0 0 var(--accent);
  }

  button {
    display: flex;
    flex: 1;
    align-items: center;
    gap: 10px;
    min-height: 34px;
    padding: 4px 11px;
    text-align: left;
  }

  button:disabled {
    color: var(--text-dim);
  }

  button > :global(.neutral),
  button > :global(.red) {
    margin-left: auto;
  }

  p {
    padding: 8px 11px;
    color: var(--text-muted);
  }
</style>
