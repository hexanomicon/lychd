<!-- @component The frame around every Nexus view: its sidebar, the shared Codex state and the draft. -->
<script lang="ts">
  import type { Snippet } from "svelte";
  import { getApi } from "#lib/api/context.ts";
  import SectionNav from "#lib/components/layout/SectionNav.svelte";
  import { Codex, setCodex } from "./codex/codex.svelte.ts";
  import CodexStatus from "./codex/CodexStatus.svelte";
  import ReviewDraftDialog from "./codex/ReviewDraftDialog.svelte";
  import { nexusNavigation } from "./navigation.ts";

  let { pathname, children }: { pathname: string; children: Snippet } = $props();

  const codex = new Codex(getApi().codex);
  setCodex(codex);
</script>

<SectionNav title="Nexus" groups={nexusNavigation} {pathname}>
  {#snippet footer(collapsed)}<CodexStatus {collapsed} />{/snippet}
</SectionNav>
{@render children()}
{#if codex.reviewing}<ReviewDraftDialog />{/if}
