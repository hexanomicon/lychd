<!-- @component How a user's access ended, and the work that stopped with it. -->
<script lang="ts">
  import type { AccessEnd } from "#lib/api/access.ts";
  import Chip from "#lib/components/controls/Chip.svelte";
  import InspectorSection from "#lib/components/inspector/InspectorSection.svelte";
  import KeyValue from "#lib/components/inspector/KeyValue.svelte";
  import { formatTimestamp } from "#lib/format.ts";
  import { countDevices, runLabels } from "../wording.ts";

  let { name, ended }: { name: string; ended: AccessEnd } = $props();
</script>

<InspectorSection title="Access ended">
  <KeyValue label="When">{formatTimestamp(ended.at)} · by {ended.by}</KeyValue>
  <KeyValue label="Signed out">{countDevices(ended.devices)}</KeyValue>
  <p class="note">Vessel refuses {name} until someone restores the access.</p>
</InspectorSection>

<InspectorSection title="Work that stopped">
  {#each ended.runs as run (run.name)}
    <KeyValue label={run.name}><Chip {...runLabels[run.state]} /></KeyValue>
  {:else}
    <p>None</p>
  {/each}
  <p class="note">{name}'s conversations and results are kept.</p>
</InspectorSection>
