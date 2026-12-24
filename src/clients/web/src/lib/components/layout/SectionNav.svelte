<!-- @component The sidebar for one Altar section, such as Nexus. -->
<script lang="ts">
  import type { Snippet } from "svelte";
  import type { NavGroup } from "#lib/navigation.ts";
  import NavList from "./NavList.svelte";
  import Sidebar from "./Sidebar.svelte";

  interface Props {
    title: string;
    groups: NavGroup[];
    pathname: string;
    /** State that applies to the whole section. */
    footer?: Snippet<[collapsed: boolean]>;
  }

  let { title, groups, pathname, footer }: Props = $props();
</script>

<Sidebar label={title} width="240px" {footer}>
  {#snippet header()}<b>{title}</b>{/snippet}
  {#snippet children(collapsed)}<NavList {groups} {pathname} {collapsed} />{/snippet}
</Sidebar>

<style>
  b {
    font-size: var(--size-nav);
    font-weight: 600;
  }
</style>
