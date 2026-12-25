<!-- @component What the acting user can do with the selected user's access. -->
<script lang="ts">
  import type { Sigil, User } from "#lib/api/access.ts";
  import { getApi } from "#lib/api/context.ts";
  import ActionButton from "#lib/components/controls/ActionButton.svelte";
  import Button from "#lib/components/controls/Button.svelte";
  import InspectorActions from "#lib/components/inspector/InspectorActions.svelte";
  import { getCodex } from "#lib/nexus/codex/codex.svelte.ts";
  import DiscardButton from "#lib/nexus/codex/DiscardButton.svelte";
  import { refuseLink, refuseSuspension } from "../rules.ts";
  import EditSigilsDialog from "./EditSigilsDialog.svelte";
  import SignInLinkDialog from "./SignInLinkDialog.svelte";
  import SuspendDialog from "./SuspendDialog.svelte";

  let { user, users, sigils }: { user: User; users: User[]; sigils: Sigil[] } = $props();

  const api = getApi();
  const codex = getCodex();
  const noLink = $derived(refuseLink(user, api.user));
  const noSuspension = $derived(refuseSuspension(user, users, api.user));
  const reasons = $derived([noLink, noSuspension].filter((reason) => reason));
  let open = $state<"sigils" | "link" | "suspend">();
  const onclose = (): void => {
    open = undefined;
  };
</script>

<InspectorActions>
  {#if user.ended}
    <ActionButton action={() => codex.run(() => api.access.restore(user.id))}>Restore access</ActionButton>
    <Button disabled title="Orb is not built yet">Open in Orb</Button>
  {:else}
    <Button onclick={() => (open = "sigils")}>Edit Sigils</Button>
    {#if user.change}<DiscardButton change={user.change} />{/if}
  {/if}
  {#if user.change}<Button onclick={() => (codex.reviewing = true)}>Review draft</Button>{/if}

  {#if user.active && !user.ended}
    <Button disabled={!!noLink} onclick={() => (open = "link")}>New sign-in link</Button>
    {#if user.devices.length > 1 && user.id === api.user.id}
      <ActionButton action={() => codex.run(() => api.access.signOut(user.id))}>Sign out other devices</ActionButton>
    {/if}
    <Button variant="danger" disabled={!!noSuspension} onclick={() => (open = "suspend")}>Suspend</Button>
    {#each reasons as reason (reason)}<p>{reason}</p>{/each}
  {/if}
</InspectorActions>

{#if open === "sigils"}<EditSigilsDialog {user} {users} {sigils} {onclose} />{/if}
{#if open === "link"}<SignInLinkDialog {user} {onclose} />{/if}
{#if open === "suspend"}<SuspendDialog {user} {onclose} />{/if}

<style>
  p {
    flex-basis: 100%;
    color: var(--text-muted);
    font-size: var(--size-small);
  }
</style>
