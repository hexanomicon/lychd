<!-- @component Ends a user's access at once, and removes the user from the Codex on request. -->
<script lang="ts">
  import type { User } from "#lib/api/access.ts";
  import { getApi } from "#lib/api/context.ts";
  import CheckRow from "#lib/components/controls/CheckRow.svelte";
  import type { PreviewLine } from "#lib/components/dialog/change-preview.ts";
  import { getCodex } from "#lib/nexus/codex/codex.svelte.ts";
  import { Edit } from "#lib/state/edit.svelte.ts";
  import AccessEditDialog from "../AccessEditDialog.svelte";
  import { NOTHING } from "../rules.ts";
  import { countDevices } from "../wording.ts";

  let { user, onclose }: { user: User; onclose: () => void } = $props();

  const api = getApi();
  const codex = getCodex();
  const edit = new Edit({ remove: false }, ({ remove }) => api.access.suspend(user.id, remove));

  const now = $derived.by((): PreviewLine[] => [
    user.devices.length
      ? { tone: "warning", text: `Signs ${user.name} out of ${countDevices(user.devices.length)}.` }
      : { tone: "warning", text: `${user.name} can no longer sign in.` },
    { tone: "good", text: `Keeps ${user.name}'s conversations and results.` },
    edit.value.remove && !codex.waitsUntil
      ? { tone: "warning", text: `Removes ${user.name} for good. Only adding the user again gives access back.` }
      : { tone: "good", text: "Restore access brings everything back that the Codex allows." },
  ]);
</script>

<AccessEditDialog
  title="Suspend {user.name}?"
  {edit}
  removes
  action="Suspend now"
  change={{ user: user.id, holding: NOTHING }}
  preview={{ now, later: [] }}
  {onclose}
>
  <CheckRow
    label="Also remove {user.name}"
    description="Takes {user.name} out of the Codex{codex.waitsUntil
      ? ` once ${codex.waitsUntil}`
      : ''}. Access ends now either way."
    bind:checked={edit.value.remove}
  />
</AccessEditDialog>
