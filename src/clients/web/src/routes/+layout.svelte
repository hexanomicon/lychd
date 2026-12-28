<script lang="ts">
  import { page } from "$app/state";
  import type { Snippet } from "svelte";
  import { setApi } from "#lib/api/context.ts";
  import AltarShell from "#lib/components/layout/AltarShell.svelte";
  import { createMockApi } from "#mocks/index.ts";
  import { scenarioFrom } from "#mocks/scenarios.ts";
  import "../styles/base.css";

  let { children }: { children: Snippet } = $props();

  // The only place that chooses the API. Swap the mock here once Vessel serves the real one.
  const api = createMockApi(scenarioFrom(page.url.search));
  setApi(api);
</script>

<AltarShell pathname={page.url.pathname} userName={api.user.name}>{@render children()}</AltarShell>
