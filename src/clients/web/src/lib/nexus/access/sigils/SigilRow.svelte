<!-- @component One Sigil in the Sigils list. -->
<script lang="ts">
  import type { Sigil } from "#lib/api/access.ts";
  import Chips from "#lib/components/controls/Chips.svelte";
  import ListRow from "#lib/components/list/ListRow.svelte";
  import DraftValue from "#lib/nexus/codex/DraftValue.svelte";
  import type { Selection } from "#lib/state/selection.svelte.ts";
  import { accessAfterDraft, permissionsIn, shownAccess } from "../rules.ts";
  import { describeHolders, statusOf } from "../wording.ts";

  let { sigil, selection }: { sigil: Sigil; selection: Selection } = $props();

  const count = $derived(permissionsIn(shownAccess(sigil)).length);
  const planned = $derived(permissionsIn(accessAfterDraft(sigil)).length);
</script>

<ListRow
  icon="sigil"
  name={sigil.name}
  detail={sigil.summary}
  selected={selection.key === sigil.id}
  struck={sigil.state === "removed"}
  onselect={(row) => selection.select(sigil.id, row)}
>
  <td>
    {count}
    {#if planned !== count}<DraftValue text={String(planned)} />{/if}
  </td>
  <td class="secondary">{describeHolders(sigil.heldBy)}</td>
  <td><Chips labels={statusOf(sigil)} dot /></td>
</ListRow>
