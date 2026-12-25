<!-- @component Nexus › Users: who can sign in, what each person holds, and when they were last here. -->
<script lang="ts">
  import { untrack } from "svelte";
  import { getApi } from "#lib/api/context.ts";
  import Button from "#lib/components/controls/Button.svelte";
  import Icon from "#lib/components/controls/Icon.svelte";
  import EmptyState from "#lib/components/layout/EmptyState.svelte";
  import Loaded from "#lib/components/layout/Loaded.svelte";
  import Workspace from "#lib/components/layout/Workspace.svelte";
  import ListSection from "#lib/components/list/ListSection.svelte";
  import { getCodex } from "#lib/nexus/codex/codex.svelte.ts";
  import ReactorNotice from "#lib/nexus/codex/ReactorNotice.svelte";
  import { Resource } from "#lib/state/resource.svelte.ts";
  import { Selection } from "#lib/state/selection.svelte.ts";
  import AddUserDialog from "./AddUserDialog.svelte";
  import UserInspector from "./UserInspector.svelte";
  import UserRow from "./UserRow.svelte";

  let { open }: { open?: string } = $props();

  const columns = [{ label: "Sigils", wide: true }, { label: "Status" }, { label: "Last seen", secondary: true }];

  const api = getApi();
  const codex = getCodex();
  const access = new Resource(async () => {
    void codex.revision;
    const [users, sigils] = await Promise.all([api.access.users(), api.access.sigils()]);
    const isOther = ({ id }: { id: string }): number => Number(id !== api.user.id);
    return { users: users.toSorted((a, b) => isOther(a) - isOther(b) || a.name.localeCompare(b.name)), sigils };
  });
  const selection = new Selection(untrack(() => open));
  const selected = $derived(access.data?.users.find(({ id }) => id === selection.key));
  let adding = $state(false);
</script>

{#snippet addUser()}
  <Button variant="primary" onclick={() => (adding = true)}><Icon name="plus" />Add user</Button>
{/snippet}

<Workspace kicker="Local vessel · Access" title="Users" {selection}>
  {#snippet actions()}{@render addUser()}{/snippet}

  <Loaded resource={access}>
    {#snippet children({ users, sigils })}
      <ReactorNotice view="Users" />
      <ListSection title="Users" untitled nameColumn="User" {columns}>
        {#each users as user (user.id)}
          <UserRow {user} {sigils} {selection} />
        {/each}
      </ListSection>
      {#if users.length === 1}
        <EmptyState
          icon="users"
          title="Only you can use this instance"
        >
          Add a user to share it. Each person signs in with a one-time link, and the Sigils you give them decide what
          they can do.
          {#snippet actions()}
            {@render addUser()}
            <Button href="/nexus/sigils"><Icon name="sigil" />View Sigils</Button>
          {/snippet}
        </EmptyState>
      {/if}
    {/snippet}
  </Loaded>

  {#snippet inspector()}
    {#if selected && access.data}
      <UserInspector user={selected} {...access.data} />
    {:else}
      <p>Select a user to see what they can do.</p>
    {/if}
  {/snippet}
</Workspace>

{#if adding && access.data}
  <AddUserDialog {...access.data} onclose={() => (adding = false)} onshow={({ id }) => selection.select(id)} />
{/if}
