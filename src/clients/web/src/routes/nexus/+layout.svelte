<script lang="ts">
  import { page } from "$app/state";
  import type { Snippet } from "svelte";
  import NexusSection from "#lib/nexus/NexusSection.svelte";

  let { children }: { children: Snippet } = $props();
</script>

<NexusSection pathname={page.url.pathname}>{@render children()}</NexusSection>
