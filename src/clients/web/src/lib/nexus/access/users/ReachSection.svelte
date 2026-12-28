<!-- @component Where Altar accepts connections from, for an owner who is alone on the instance. -->
<script lang="ts">
  import { getApi } from "#lib/api/context.ts";
  import Chip from "#lib/components/controls/Chip.svelte";
  import InspectorSection from "#lib/components/inspector/InspectorSection.svelte";
  import KeyValue from "#lib/components/inspector/KeyValue.svelte";
  import Loaded from "#lib/components/layout/Loaded.svelte";
  import { Resource } from "#lib/state/resource.svelte.ts";

  const api = getApi();
  const reach = new Resource(() => api.access.reach());
</script>

<InspectorSection title="Who can reach Altar">
  <Loaded resource={reach}>
    {#snippet children(places)}
      {#each places as { name, open, peers } (name)}
        <KeyValue label={name}>
          {peers?.join(", ")}
          <Chip text={open ? "Open" : "Closed"} tone={open ? "green" : "neutral"} />
        </KeyValue>
      {/each}
    {/snippet}
  </Loaded>
  <p class="note">Reaching Altar is not access. Every device still signs in.</p>
</InspectorSection>
