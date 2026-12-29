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
  const unavailable = ({ label }: NavItem): boolean => !!api.unavailable?.includes(label);
  const attentionTo = (label: string): string | undefined => {
    const reasons = codex.status.data?.attention.filter(({ view }) => view === label) ?? [];
    return reasons.map(({ reason }) => reason).join(" ") || undefined;
  };
  const groups = $derived(
    nexusNavigation.map((group) => ({
      ...group,
      items: group.items
        .filter((item) => unavailable(item) || allowed(item))
        .map((item) => ({
          ...item,
          href: unavailable(item) ? undefined : item.href,
          attention: attentionTo(item.label),
        })),
    })),
  );
  /** The view behind the address. */
  const view = $derived(nexusNavigation.flatMap(({ items }) => items).find(({ href }) => href === pathname));
</script>

<SectionNav title="Nexus" {groups} {pathname}>
  {#snippet footer(collapsed)}<CodexStatus {collapsed} />{/snippet}
</SectionNav>
{#if view && unavailable(view)}
  <main><p>Vessel does not have {view.label} yet.</p></main>
{:else if view?.needs && !allowed(view)}
  <main><p>Opening {view.label} takes the permission <b>{labelOf(view.needs)}</b>.</p></main>
{:else}
  {@render children()}
{/if}
{#if codex.reviewing}<ReviewDraftDialog />{/if}

<style>
  main {
    padding: 50px;
  }
</style>
