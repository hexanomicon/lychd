<!--
  @component The dialog for every edit that can take access away.
  It separates what takes effect now from what waits, and names the runs that stop before the user confirms.
-->
<script lang="ts">
  import type { ComponentProps } from "svelte";
  import type { AccessEdit } from "#lib/api/access.ts";
  import { getApi } from "#lib/api/context.ts";
  import type { PreviewLine } from "#lib/components/dialog/change-preview.ts";
  import ChangePreview from "#lib/components/dialog/ChangePreview.svelte";
  import { getCodex } from "#lib/nexus/codex/codex.svelte.ts";
  import CodexEditDialog from "#lib/nexus/codex/CodexEditDialog.svelte";
  import { Resource } from "#lib/state/resource.svelte.ts";
  import { describeImpact, type EditPreview } from "./wording.ts";

  interface Props extends Omit<ComponentProps<typeof CodexEditDialog>, "effect"> {
    /** The edit as Vessel would check it for the runs it stops. */
    change: AccessEdit;
    preview: EditPreview;
  }

  let { change, preview, ready = true, children, ...rest }: Props = $props();

  const api = getApi();
  const codex = getCodex();
  const impact = new Resource(() => api.access.impact($state.snapshot(change)));

  const { now, later } = $derived(preview);
  const effect = $derived(now.length ? (later.length ? "both" : "now") : "later");
  const stopped = $derived.by((): PreviewLine[] => {
    if (impact.failed) return [{ tone: "warning", text: "Vessel could not say which runs this stops." }];
    return impact.data && !impact.loading ? describeImpact(impact.data) : [];
  });
  /** Everything that happens at once, with what the user loses first. */
  const atOnce = $derived(
    [...now, ...stopped].toSorted((a, b) => Number(b.tone === "warning") - Number(a.tone === "warning")),
  );
  let dialog: CodexEditDialog;

  export function close(): void {
    dialog.close();
  }
</script>

<!-- The runs that stop are part of what the user confirms, so saving waits for them. -->
<CodexEditDialog bind:this={dialog} {...rest} ready={ready && !impact.loading} {effect}>
  {@render children()}
  {#if ready}
    {#if now.length}<ChangePreview title="Takes effect now" lines={atOnce} />{/if}
    {#if later.length}<ChangePreview title="Once {codex.waitsUntil}" lines={later} />{/if}
    {#if !now.length && !later.length}
      <ChangePreview lines={[{ tone: "info", text: "What users can do stays the same." }]} />
    {/if}
  {/if}
</CodexEditDialog>
