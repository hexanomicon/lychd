<script lang="ts">
  import { page } from "$app/state";
  import UsersView from "#lib/nexus/access/users/UsersView.svelte";
</script>

<svelte:head><title>Users · Nexus</title></svelte:head>

<!-- A link such as `?open=ada` leads to one entry. -->
<UsersView open={page.url.searchParams.get("open") ?? undefined} />
