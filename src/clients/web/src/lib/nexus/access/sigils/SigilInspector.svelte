<!-- @component What the selected Sigil allows, who holds it, and what can be done with it. -->
<script lang="ts">
  import type { Sigil } from "#lib/api/access.ts";
  import { getApi } from "#lib/api/context.ts";
  import Chips from "#lib/components/controls/Chips.svelte";
  import InspectorHeader from "#lib/components/inspector/InspectorHeader.svelte";
  import InspectorSection from "#lib/components/inspector/InspectorSection.svelte";
  import KeyValue from "#lib/components/inspector/KeyValue.svelte";
  import StagedChangeSection from "#lib/nexus/codex/StagedChangeSection.svelte";
  import AllowsList from "../AllowsList.svelte";
  import { can } from "../permissions.ts";
  import { shownAccess } from "../rules.ts";
  import { describeTerm, statusOf } from "../wording.ts";
  import SigilActions from "./SigilActions.svelte";

  let { sigil, sigils, onshow }: { sigil: Sigil; sigils: Sigil[]; onshow: (sigil: Sigil) => void } = $props();

  const canManage = can(getApi().user, "manage-access");
</script>

<InspectorHeader
  kicker={sigil.custom ? "Custom Sigil" : "Default Sigil"}
  title={sigil.name}
  detail="runes/access/sigils/{sigil.id}.toml"
>
  {#snippet chips()}<Chips labels={statusOf(sigil)} dot />{/snippet}
</InspectorHeader>

{#if sigil.change}<StagedChangeSection change={sigil.change} />{/if}

<InspectorSection title="Allows" scrolls>
  <AllowsList access={shownAccess(sigil)} />
</InspectorSection>

<InspectorSection title="Held by" scrolls>
  {#each sigil.heldBy as holder (holder.id)}
    <KeyValue label={holder.name} href={canManage ? `/nexus/users?open=${holder.id}` : undefined}>
      {describeTerm(holder)}
    </KeyValue>
  {:else}
    <p>Nobody yet</p>
  {/each}
</InspectorSection>

{#if canManage}{#key sigil.id}<SigilActions {sigil} {sigils} {onshow} />{/key}{/if}
