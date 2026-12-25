<!-- @component Removes a custom Sigil. Its access ends at once for everyone who holds it. -->
<script lang="ts">
  import type { Sigil } from "#lib/api/access.ts";
  import { getApi } from "#lib/api/context.ts";
  import { getCodex } from "#lib/nexus/codex/codex.svelte.ts";
  import { Edit } from "#lib/state/edit.svelte.ts";
  import AccessEditDialog from "../AccessEditDialog.svelte";
  import { describeHolders, previewSigil } from "../wording.ts";

  let { sigil, onclose }: { sigil: Sigil; onclose: () => void } = $props();

  const api = getApi();
  const codex = getCodex();
  const edit = new Edit(undefined, () => api.access.removeSigil(sigil.id));
  const preview = $derived(previewSigil(sigil, { name: sigil.name, access: {} }, !!codex.waitsUntil));
</script>

<AccessEditDialog
  title="Remove {sigil.name}?"
  {edit}
  removes
  action="Remove Sigil"
  change={{ sigil: sigil.id, access: {} }}
  {preview}
  {onclose}
>
  <p>Held by: {describeHolders(sigil.heldBy)}.</p>
  {#if codex.waitsUntil}<p>Its access ends now. The Sigil itself leaves the Codex once {codex.waitsUntil}.</p>{/if}
</AccessEditDialog>
