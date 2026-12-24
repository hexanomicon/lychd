<!-- @component The frame around every Altar page: global navigation beside the open section. -->
<script lang="ts">
  import type { Snippet } from "svelte";
  import GlobalNav from "./GlobalNav.svelte";

  let { pathname, userName, children }: { pathname: string; userName: string; children: Snippet } = $props();
</script>

<div>
  <GlobalNav {pathname} {userName} />
  {@render children()}
</div>

<style>
  div {
    display: flex;
    height: 100dvh;
  }
</style>
