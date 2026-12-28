<!-- Renders a Nexus view as the app does: with an API in context, inside the Nexus frame. -->
<script lang="ts">
  import { type Component, untrack } from "svelte";
  import { type AltarApi, setApi } from "#lib/api/context.ts";
  import NexusSection from "#lib/nexus/NexusSection.svelte";

  let { api, view: View, pathname }: { api: AltarApi; view: Component; pathname: string } = $props();
  setApi(untrack(() => api));
</script>

<NexusSection {pathname}><View /></NexusSection>
