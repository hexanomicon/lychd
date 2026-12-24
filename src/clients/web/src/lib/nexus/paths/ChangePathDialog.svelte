<!-- @component Confirms a change to a shared path: another access mode, or the end of sharing. -->
<script lang="ts">
  import { untrack } from "svelte";
  import { getApi } from "#lib/api/context.ts";
  import type { PathEntry, ShareRequest } from "#lib/api/paths.ts";
  import BeforeAfter from "#lib/components/dialog/BeforeAfter.svelte";
  import type { PreviewLine } from "#lib/components/dialog/change-preview.ts";
  import ChangePreview from "#lib/components/dialog/ChangePreview.svelte";
  import CodexEditDialog from "#lib/nexus/codex/CodexEditDialog.svelte";
  import { Edit } from "#lib/state/edit.svelte.ts";
  import { parentRule, rulesAfterDraft } from "./rules.ts";
  import { accessText, describeWithoutRule, explainRule, explainWithdrawal } from "./wording.ts";

  interface Props {
    entry: PathEntry;
    entries: PathEntry[];
    /** The new access, or undefined to stop sharing the path. */
    access: ShareRequest["access"] | undefined;
    onclose: () => void;
  }

  let { entry, entries, access, onclose }: Props = $props();

  const api = getApi();
  const edit = new Edit(
    untrack(() => access),
    (newAccess) =>
      newAccess
        ? api.paths.share({ path: entry.path, access: newAccess, mountPath: entry.mountPath })
        : api.paths.stopSharing(entry.resolvedPath),
  );

  const rules = $derived(rulesAfterDraft(entries));
  const parent = $derived(parentRule(entry.resolvedPath, rules));

  const title = $derived(
    access ? `Make ${entry.name} ${accessText[access].toLowerCase()}?` : `Stop sharing ${entry.name}?`,
  );
  const after = $derived(access ? accessText[access] : describeWithoutRule(entry.resolvedPath, rules));
  const lines = $derived.by((): PreviewLine[] => {
    if (access === "read-write") return explainRule({ ...entry, access }, rules);
    if (access) return [...explainRule({ ...entry, access }, rules), ...explainWithdrawal(entry)];
    const result = parent
      ? `${parent.path} stays shared, so this path remains reachable through it.`
      : "Vessel and its jobs can no longer open this path.";
    return [{ tone: "info", text: result }, ...explainWithdrawal(entry)];
  });
</script>

<CodexEditDialog {title} {edit} removes={!access} {onclose}>
  <p>{entry.resolvedPath}</p>
  <BeforeAfter before={accessText[entry.access]} {after} />
  <ChangePreview {lines} />
</CodexEditDialog>

<style>
  p {
    overflow-wrap: anywhere;
    font-family: var(--font-mono);
    font-size: var(--size-small);
  }
</style>
