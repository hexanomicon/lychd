<!-- @component Takes one staged change out of the draft. It is hidden from users who may not make such a change. -->
<script lang="ts">
  import type { StagedChange } from "#lib/api/codex.ts";
  import { getApi } from "#lib/api/context.ts";
  import ActionButton from "#lib/components/controls/ActionButton.svelte";
  import { can } from "#lib/nexus/access/permissions.ts";
  import { getCodex } from "./codex.svelte.ts";

  let { change }: { change: StagedChange } = $props();

  const { user } = getApi();
  const codex = getCodex();
</script>

{#if can(user, change.needs)}
  <ActionButton action={() => codex.discard(change.id)}>
    {change.reduces ? "Discard and restore access" : "Discard this change"}
  </ActionButton>
{/if}
