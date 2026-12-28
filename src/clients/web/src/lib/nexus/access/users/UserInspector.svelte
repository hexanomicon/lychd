<!-- @component Everything Nexus knows about the selected user, and what can be done with their access. -->
<script lang="ts">
  import type { Sigil, User } from "#lib/api/access.ts";
  import Chip from "#lib/components/controls/Chip.svelte";
  import Chips from "#lib/components/controls/Chips.svelte";
  import InspectorHeader from "#lib/components/inspector/InspectorHeader.svelte";
  import InspectorSection from "#lib/components/inspector/InspectorSection.svelte";
  import KeyValue from "#lib/components/inspector/KeyValue.svelte";
  import { formatDay } from "#lib/format.ts";
  import { codexStateLabels } from "#lib/nexus/codex/status.ts";
  import StagedChangeSection from "#lib/nexus/codex/StagedChangeSection.svelte";
  import AllowsList from "../AllowsList.svelte";
  import { accessOf, isLastOwner, shownAccess, shownHolding } from "../rules.ts";
  import { describeLink, describeTerm, nameOfSigil, statusOf } from "../wording.ts";
  import AccessEnded from "./AccessEnded.svelte";
  import DeviceList from "./DeviceList.svelte";
  import ReachSection from "./ReachSection.svelte";
  import UserActions from "./UserActions.svelte";

  let { user, users, sigils }: { user: User; users: User[]; sigils: Sigil[] } = $props();

  const holding = $derived(shownHolding(user));
</script>

<InspectorHeader kicker="User" title={user.name} detail="runes/access/users/{user.id}.toml">
  {#snippet chips()}<Chips labels={statusOf(user)} dot />{/snippet}
</InspectorHeader>

<InspectorSection title="Identity">
  <KeyValue label="Sign-in name">{user.id}</KeyValue>
  {#if user.note}<KeyValue label="Note">{user.note}</KeyValue>{/if}
  {#if user.state === "invited"}<KeyValue label="Sign-in">{describeLink(user)}</KeyValue>{/if}
</InspectorSection>

{#if user.ended}<AccessEnded name={user.name} ended={user.ended} />{/if}
{#if user.change}<StagedChangeSection change={user.change} />{/if}

<InspectorSection title="Sigils">
  {#if holding.owner}<KeyValue label="Owner">Every permission</KeyValue>{/if}
  {#each holding.grants as grant (grant.sigil)}
    <KeyValue label={nameOfSigil(grant.sigil, sigils)} href="/nexus/sigils?open={grant.sigil}">
      {describeTerm(grant)}
    </KeyValue>
  {:else}
    {#if !holding.owner}<p>None</p>{/if}
  {/each}
  {#if isLastOwner(user, users)}
    <p class="note">
      If the last Owner is locked out, <code>lychd recovery</code> on the host prints a code to sign in.
    </p>
  {/if}
</InspectorSection>

{#if !user.ended}
  <InspectorSection title={user.active ? "Can do" : "Will be able to do"} scrolls>
    <AllowsList access={accessOf(holding, sigils, user.active ? undefined : shownAccess)} empty="Only Settings" />
  </InspectorSection>

  <InspectorSection title="Signed in on">
    <DeviceList userId={user.id} devices={user.devices} />
  </InspectorSection>

  {#if users.length === 1}<ReachSection />{/if}
{/if}

{#if user.history.length}
  <InspectorSection title="Recent changes">
    {#each user.history as { at, text, by, codex } (at + text)}
      <KeyValue label="{formatDay(at)} · {text} by {by}">
        <Chip {...codex ? codexStateLabels[codex] : { text: "Applied", tone: "green" }} />
      </KeyValue>
    {/each}
  </InspectorSection>
{/if}

<!-- A failed action belongs to one user, so another user starts without its message. -->
{#key user.id}<UserActions {user} {users} {sigils} />{/key}
