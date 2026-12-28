<script lang="ts">
  import { page } from "$app/state";
  import SigilsView from "#lib/nexus/access/sigils/SigilsView.svelte";
</script>

<svelte:head><title>Sigils · Nexus</title></svelte:head>

<!-- A link such as `?open=ada` leads to one entry. -->
<SigilsView open={page.url.searchParams.get("open") ?? undefined} />
