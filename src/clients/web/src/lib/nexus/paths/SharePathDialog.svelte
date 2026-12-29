<!-- @component Shares a new path, or changes the access of one that is already shared. -->
<script lang="ts">
  import { untrack } from "svelte";
  import { getApi } from "#lib/api/context.ts";
  import type { FolderEntry, PathEntry, PathsSnapshot, ShareRequest } from "#lib/api/paths.ts";
  import Button from "#lib/components/controls/Button.svelte";
  import Notice from "#lib/components/controls/Notice.svelte";
  import RadioCards from "#lib/components/controls/RadioCards.svelte";
  import TextField from "#lib/components/controls/TextField.svelte";
  import ChangePreview from "#lib/components/dialog/ChangePreview.svelte";
  import CodexEditDialog from "#lib/nexus/codex/CodexEditDialog.svelte";
  import { Edit } from "#lib/state/edit.svelte.ts";
  import { Resource } from "#lib/state/resource.svelte.ts";
  import PathPicker from "./PathPicker.svelte";
  import {
    asDirectory,
    asKind,
    expandHome,
    folderOf,
    isAbsolute,
    nameOf,
    refusalFor,
    rulesAfterDraft,
    samePath,
    shortenHome,
  } from "./rules.ts";
  import { explainRule } from "./wording.ts";

  interface Props {
    snapshot: PathsSnapshot;
    onclose: () => void;
    /** Shows a path in the list, when it is already shared as requested. */
    onshow: (entry: PathEntry) => void;
  }

  let { snapshot, onclose, onshow }: Props = $props();

  const accessOptions = [
    {
      value: "read-only",
      label: "Read only",
      description: "Open, list and search files. Nothing can be changed.",
    },
    { value: "read-write", label: "Read and write", description: "Also create, change and delete files." },
  ] as const;

  const api = getApi();
  const home = untrack(() => snapshot.home);
  // Without a `mountPath`, the field shows the one that the chosen path already has.
  const edit: Edit<ShareRequest> = new Edit<ShareRequest>({ path: "", access: "read-only" }, () =>
    api.paths.share(request),
  );
  let folder = $state(asDirectory(home));
  let dialog: CodexEditDialog;

  const path = $derived(edit.value.path.trim());
  const resolvedPath = $derived(expandHome(path, home));
  const shared = $derived(
    snapshot.entries.find((entry) => entry.owner === "operator" && samePath(entry.resolvedPath, resolvedPath)),
  );
  const mountPath = $derived(edit.value.mountPath ?? shared?.mountPath ?? "");
  const request = $derived<ShareRequest>({
    path,
    access: edit.value.access,
    mountPath: mountPath.trim() || undefined,
  });

  const found = new Resource(() => lookUp(path));
  // Vessel checks the path again when it saves, so a lookup that fails does not block the change.
  const checked = $derived(found.failed || found.data?.path === request.path);
  const refusal = $derived(
    request.path && checked ? refusalFor(request, snapshot, found.failed || !!found.data?.exists) : undefined,
  );
  const ready = $derived(!!request.path && checked && !refusal);
  const preview = $derived.by(() => {
    const kind = found.data?.entry?.kind;
    const lines = explainRule(
      { path: kind ? asKind(request.path, kind) : request.path, resolvedPath, access: request.access },
      rulesAfterDraft(snapshot.entries),
    );
    if (request.mountPath) lines.push({ tone: "info", text: `Containers see it at ${request.mountPath}.` });
    if (shared?.mountPath && !samePath(shared.mountPath, request.mountPath ?? "")) {
      lines.push({ tone: "warning", text: `Containers no longer see it at ${shared.mountPath}.` });
    }
    if (found.failed) {
      lines.push({ tone: "warning", text: "This path could not be checked yet. Vessel checks it when it saves." });
    }
    return lines;
  });

  /** Look a path up in its folder, to learn whether it exists and whether it is a folder itself. */
  async function lookUp(path: string): Promise<{ path: string; exists: boolean; entry?: FolderEntry }> {
    if (!isAbsolute(path)) return { path, exists: false };
    const target = expandHome(path, home);
    const listing = await api.paths.browse(folderOf(target), nameOf(target).startsWith("."));
    // Vessel resolves links in the folder, so the paths can differ while the name is the same.
    const entry = listing?.entries.find(({ name }) => name === nameOf(target));
    return { path, entry, exists: !!entry || !!listing?.truncated };
  }

  function choose(path: string): void {
    edit.value.path = path;
    // Emptying Mount as only counts for the path it was emptied for.
    edit.value.mountPath ||= undefined;
  }

  function type(path: string): void {
    choose(path);
    if (isAbsolute(path.trim())) folder = folderOf(expandHome(path.trim(), home));
  }

  function pick({ path, kind }: FolderEntry): void {
    choose(asKind(shortenHome(path, home), kind));
  }

  function show(entry: PathEntry): void {
    dialog.close();
    onshow(entry);
  }
</script>

<CodexEditDialog bind:this={dialog} title="Share a path" {edit} {ready} {onclose}>
  <TextField
    label="Path"
    placeholder="~/Documents/"
    code
    autofocus
    invalid={!!refusal}
    bind:value={() => edit.value.path, type}
  />
  <PathPicker bind:folder selected={resolvedPath} {snapshot} onpick={pick} />
  <RadioCards legend="Access" options={[...accessOptions]} bind:value={edit.value.access} />
  {#if api.paths.customMounts}
    <TextField
      label="Mount as"
      placeholder={resolvedPath}
      code
      hint="The path inside containers. Leave it empty to use the same path as on the host."
      bind:value={() => mountPath, (value) => (edit.value.mountPath = value)}
    />
  {/if}

  {#if refusal}
    {@const { message, existing } = refusal}
    <Notice tone="red">
      <p>{message}</p>
      {#if existing}<Button onclick={() => show(existing)}>Show {existing.name} in the list</Button>{/if}
    </Notice>
  {:else if ready}
    <ChangePreview lines={preview} />
  {/if}
</CodexEditDialog>
