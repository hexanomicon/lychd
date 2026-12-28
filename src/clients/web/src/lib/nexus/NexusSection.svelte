<!-- @component The frame around every Nexus view: its sidebar, the shared Codex state and the draft. -->
<script lang="ts">
  import type { Snippet } from "svelte";
  import { getApi } from "#lib/api/context.ts";
  import SectionNav from "#lib/components/layout/SectionNav.svelte";
  import type { NavItem } from "#lib/navigation.ts";
  import { can, labelOf } from "./access/permissions.ts";
  import { Codex, setCodex } from "./codex/codex.svelte.ts";
  import CodexStatus from "./codex/CodexStatus.svelte";
  import ReviewDraftDialog from "./codex/ReviewDraftDialog.svelte";
  import { nexusNavigation } from "./navigation.ts";

  let { pathname, children }: { pathname: string; children: Snippet } = $props();

  const api = getApi();
  const codex = new Codex(api.codex);
  setCodex(codex);

  const allowed = ({ needs }: NavItem): boolean => !needs || can(api.user, needs);
  const attentionTo = (label: string): string | undefined => {
    const reasons = codex.status.data?.attention.filter(({ view }) => view === label) ?? [];
    return reasons.map(({ reason }) => reason).join(" ") || undefined;
  };
  const groups = $derived(
    nexusNavigation.map((group) => ({
      ...group,
      items: group.items.filter(allowed).map((item) => ({ ...item, attention: attentionTo(item.label) })),
    })),
  );
  /** The view behind the address, when the user may not open it. */
  const refused = $derived(
    nexusNavigation.flatMap(({ items }) => items).find((item) => item.href === pathname && !allowed(item)),
  );
</script>

<SectionNav title="Nexus" {groups} {pathname}>
  {#snippet footer(collapsed)}<CodexStatus {collapsed} />{/snippet}
</SectionNav>
{#if refused?.needs}
  <main><p>Opening {refused.label} takes the permission <b>{labelOf(refused.needs)}</b>.</p></main>
{:else}
  {@render children()}
{/if}
{#if codex.reviewing}<ReviewDraftDialog />{/if}

<style>
  main {
    padding: 50px;
  }
</style>
