<!-- @component What a user with Manage access can do with the selected Sigil. -->
<script lang="ts">
  import type { Sigil } from "#lib/api/access.ts";
  import Button from "#lib/components/controls/Button.svelte";
  import InspectorActions from "#lib/components/inspector/InspectorActions.svelte";
  import { getCodex } from "#lib/nexus/codex/codex.svelte.ts";
  import DiscardButton from "#lib/nexus/codex/DiscardButton.svelte";
  import RemoveSigilDialog from "./RemoveSigilDialog.svelte";
  import SigilDialog from "./SigilDialog.svelte";

  let { sigil, sigils, onshow }: { sigil: Sigil; sigils: Sigil[]; onshow: (sigil: Sigil) => void } = $props();

  const codex = getCodex();
  let open = $state<"edit" | "copy" | "remove">();
  const onclose = (): void => {
    open = undefined;
  };
</script>

<InspectorActions>
  {#if sigil.state !== "removed"}
    <Button onclick={() => (open = "edit")}>Edit</Button>
    <Button onclick={() => (open = "copy")}>Copy</Button>
  {/if}
  {#if sigil.change}
    <DiscardButton change={sigil.change} />
    <Button onclick={() => (codex.reviewing = true)}>Review draft</Button>
  {/if}
  {#if sigil.custom && sigil.state === "active"}
    <Button variant="danger" onclick={() => (open = "remove")}>Remove</Button>
  {/if}
</InspectorActions>

{#if open === "edit"}<SigilDialog {sigil} {sigils} {onclose} {onshow} />{/if}
{#if open === "copy"}<SigilDialog copyOf={sigil.id} {sigils} {onclose} {onshow} />{/if}
{#if open === "remove"}<RemoveSigilDialog {sigil} {onclose} />{/if}
