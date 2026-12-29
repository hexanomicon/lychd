<script lang="ts">
  import { dev } from "$app/env";
  import { page } from "$app/state";
  import type { Snippet } from "svelte";
  import { setApi } from "#lib/api/context.ts";
  import { OperatorToken } from "#lib/api/token.svelte.ts";
  import { createVesselApi } from "#lib/api/vessel.ts";
  import AltarShell from "#lib/components/layout/AltarShell.svelte";
  import TokenPrompt from "#lib/components/layout/TokenPrompt.svelte";
  import { createMockApi } from "#mocks/index.ts";
  import { scenarioFrom } from "#mocks/scenarios.ts";
  import "../styles/base.css";

  let { children }: { children: Snippet } = $props();

  // The only place that chooses the API. A build never shows sample data, because it looks like the real thing.
  const mocked = dev && page.url.searchParams.has("mock");
  const token = new OperatorToken();
  const api = mocked ? createMockApi(scenarioFrom(page.url.search)) : createVesselApi(token);
  setApi(api);
</script>

{#if mocked || token.value}
  <AltarShell pathname={page.url.pathname} userName={api.user.name}>{@render children()}</AltarShell>
{:else}
  <TokenPrompt refused={token.refused} onsubmit={(value) => token.use(value)} />
{/if}
