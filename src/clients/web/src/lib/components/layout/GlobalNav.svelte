<!-- @component Altar's global navigation, present on every page. -->
<script lang="ts">
  import { altarNavigation } from "#lib/navigation.ts";
  import IconButton from "#lib/components/controls/IconButton.svelte";
  import NavList from "./NavList.svelte";
  import Sidebar from "./Sidebar.svelte";

  let { pathname, userName }: { pathname: string; userName: string } = $props();
</script>

<Sidebar label="Altar" width="190px">
  {#snippet header()}
    <span class="brand"><img src="/altar.svg" alt="" />Altar</span>
  {/snippet}

  {#snippet children(collapsed)}
    <NavList groups={altarNavigation} {pathname} {collapsed} size="large" />
  {/snippet}

  {#snippet footer(collapsed)}
    <div class="user" class:collapsed>
      <span class="avatar" aria-hidden="true">{userName.charAt(0)}</span>
      {#if !collapsed}<b>{userName}</b>{/if}
      <IconButton icon="settings" label="Settings are not built yet" disabled />
      <IconButton icon="bell" label="Notifications are not built yet" disabled />
    </div>
  {/snippet}
</Sidebar>

<style>
  .brand {
    display: flex;
    align-items: center;
    gap: 10px;
    font-family: var(--font-serif);
    font-size: var(--size-title);
    font-weight: 600;
  }

  img {
    width: 26px;
    height: 22px;
  }

  .user {
    display: flex;
    align-items: center;
    gap: 2px;
  }

  .user.collapsed {
    flex-direction: column;
    gap: 6px;
  }

  .user b {
    margin: 0 auto 0 8px;
  }

  .avatar {
    display: grid;
    place-items: center;
    width: 24px;
    height: 24px;
    border-radius: 50%;
    background: var(--surface-raised);
    font-size: var(--size-small);
    font-weight: 700;
  }
</style>
