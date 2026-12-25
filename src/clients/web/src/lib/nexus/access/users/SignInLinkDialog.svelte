<!-- @component Creates a one-time sign-in link and shows it once. -->
<script lang="ts">
  import type { SignInLink, User } from "#lib/api/access.ts";
  import { getApi } from "#lib/api/context.ts";
  import Button from "#lib/components/controls/Button.svelte";
  import CopyField from "#lib/components/controls/CopyField.svelte";
  import Notice from "#lib/components/controls/Notice.svelte";
  import Dialog from "#lib/components/dialog/Dialog.svelte";
  import { formatTimestamp } from "#lib/format.ts";
  import { getCodex } from "#lib/nexus/codex/codex.svelte.ts";
  import { Edit } from "#lib/state/edit.svelte.ts";

  let { user, onclose }: { user: User; onclose: () => void } = $props();

  const api = getApi();
  const codex = getCodex();
  let link = $state<SignInLink>();
  let dialog: Dialog;

  const creation = new Edit(undefined, () =>
    codex.run(async () => {
      link = await api.access.createSignInLink(user.id);
    }),
  );
</script>

<Dialog bind:this={dialog} title="New sign-in link for {user.name}" {onclose}>
  <div>
    {#if link}
      <CopyField label="Sign-in link" value={link.url} />
      <Notice tone="amber">
        <p>Nexus shows this link only once. Pass it to {user.name} through a private channel.</p>
      </Notice>
      <p>It works once, until {formatTimestamp(link.expiresAt)}.</p>
    {:else}
      <p>{user.name} opens the link to sign in. It works once and for 24 hours, and it replaces an unused one.</p>
    {/if}
    {#if creation.error}<Notice tone="red"><p>{creation.error} Try again.</p></Notice>{/if}
  </div>

  {#snippet footer()}
    {#if link}
      <Button variant="primary" onclick={() => dialog.close()}>Done</Button>
    {:else}
      <Button onclick={() => dialog.close()}>Cancel</Button>
      <Button variant="primary" onclick={() => creation.submit()}>Create link</Button>
    {/if}
  {/snippet}
</Dialog>

<style>
  div {
    display: grid;
    gap: 14px;
  }
</style>
