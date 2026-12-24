<!-- @component Takes one staged change out of the draft. -->
<script lang="ts">
  import type { StagedChange } from "#lib/api/codex.ts";
  import Button from "#lib/components/controls/Button.svelte";
  import Notice from "#lib/components/controls/Notice.svelte";
  import { Edit } from "#lib/state/edit.svelte.ts";
  import { getCodex } from "./codex.svelte.ts";

  let { change }: { change: StagedChange } = $props();

  const codex = getCodex();
  const discard = new Edit(undefined, () => codex.discard(change.id));

  async function submit(): Promise<void> {
    if (await discard.submit()) codex.changed();
  }
</script>

{#if discard.error}<Notice tone="red"><p>{discard.error} Try again.</p></Notice>{/if}
<Button onclick={submit}>Discard this change</Button>
