<!-- @component Gives and takes away a user's Sigils. What it takes away ends at once, and what it gives may wait. -->
<script lang="ts">
  import { untrack } from "svelte";
  import type { Holding, Sigil, User } from "#lib/api/access.ts";
  import { getApi } from "#lib/api/context.ts";
  import { getCodex } from "#lib/nexus/codex/codex.svelte.ts";
  import { Edit } from "#lib/state/edit.svelte.ts";
  import AccessEditDialog from "../AccessEditDialog.svelte";
  import { holdingAfterDraft, refuseHolding, sameHolding } from "../rules.ts";
  import { previewHolding } from "../wording.ts";
  import SigilPicker from "./SigilPicker.svelte";

  let { user, users, sigils, onclose }: { user: User; users: User[]; sigils: Sigil[]; onclose: () => void } = $props();

  const api = getApi();
  const codex = getCodex();
  const original = untrack(() => holdingAfterDraft(user));
  const edit = new Edit<Holding>(original, (holding) => api.access.editSigils(user.id, holding));
  const ready = $derived(
    !sameHolding(original, edit.value) && !refuseHolding(edit.value, user, { users, sigils }, api.user),
  );
</script>

<AccessEditDialog
  title="Edit Sigils of {user.name}"
  {edit}
  {ready}
  change={{ user: user.id, holding: edit.value }}
  preview={previewHolding(user, edit.value, sigils, !!codex.waitsUntil)}
  {onclose}
>
  <SigilPicker bind:owner={edit.value.owner} bind:grants={edit.value.grants} held={user} {users} {sigils} />
</AccessEditDialog>
