<!-- @component One person in the Users list. -->
<script lang="ts">
  import type { Sigil, User } from "#lib/api/access.ts";
  import { getApi } from "#lib/api/context.ts";
  import Chips from "#lib/components/controls/Chips.svelte";
  import ListRow from "#lib/components/list/ListRow.svelte";
  import DraftValue from "#lib/nexus/codex/DraftValue.svelte";
  import type { Selection } from "#lib/state/selection.svelte.ts";
  import { holdingAfterDraft, shownHolding } from "../rules.ts";
  import { describeHolding, describeLastSeen, statusOf } from "../wording.ts";

  let { user, sigils, selection }: { user: User; sigils: Sigil[]; selection: Selection } = $props();

  const api = getApi();
  const holding = $derived(shownHolding(user));
  const held = $derived(describeHolding(holding, sigils));
  const planned = $derived(describeHolding(holdingAfterDraft(user), sigils));
</script>

<ListRow
  icon="user"
  name={user.name}
  detail={user.id === api.user.id ? "You" : user.note}
  selected={selection.key === user.id}
  struck={user.state === "removed"}
  onselect={(row) => selection.select(user.id, row)}
>
  <td>
    {#if held.length}
      <Chips labels={held.map((text, index) => ({ text, tone: holding.owner && !index ? "violet" : "neutral" }))} />
    {:else}
      None
    {/if}
    {#if planned.some((text) => !held.includes(text))}<DraftValue text={planned.join(", ")} />{/if}
  </td>
  <td><Chips labels={statusOf(user)} dot /></td>
  <td class="secondary">{describeLastSeen(user)}</td>
</ListRow>
