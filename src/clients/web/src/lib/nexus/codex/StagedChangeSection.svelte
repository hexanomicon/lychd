<!-- @component The Inspector section that compares the active value with the draft. -->
<script lang="ts">
  import type { StagedChange } from "#lib/api/codex.ts";
  import BeforeAfter from "#lib/components/dialog/BeforeAfter.svelte";
  import InspectorSection from "#lib/components/inspector/InspectorSection.svelte";
  import KeyValue from "#lib/components/inspector/KeyValue.svelte";
  import { formatTimestamp } from "#lib/format.ts";

  let { change }: { change: StagedChange } = $props();
</script>

<InspectorSection title="Change">
  <BeforeAfter before={change.before} after={change.after} labels={["Active", "Draft"]} />
  <KeyValue label="Staged">{formatTimestamp(change.stagedAt)}</KeyValue>
  <KeyValue label="Staged by">{change.stagedBy}</KeyValue>
  {#if change.reduces}<p class="note">The access it takes away has already ended.</p>{/if}
</InspectorSection>
