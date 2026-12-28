<!-- @component Adds a person to this instance, with the Sigils they start with. -->
<script lang="ts">
  import type { NewUser, Sigil, User } from "#lib/api/access.ts";
  import { getApi } from "#lib/api/context.ts";
  import Button from "#lib/components/controls/Button.svelte";
  import FieldRow from "#lib/components/controls/FieldRow.svelte";
  import Notice from "#lib/components/controls/Notice.svelte";
  import TextField from "#lib/components/controls/TextField.svelte";
  import type { PreviewLine } from "#lib/components/dialog/change-preview.ts";
  import ChangePreview from "#lib/components/dialog/ChangePreview.svelte";
  import { getCodex } from "#lib/nexus/codex/codex.svelte.ts";
  import CodexEditDialog from "#lib/nexus/codex/CodexEditDialog.svelte";
  import { Edit } from "#lib/state/edit.svelte.ts";
  import { refuseHolding, refuseSignInName, runeName } from "../rules.ts";
  import { previewAccess } from "../wording.ts";
  import SigilPicker from "./SigilPicker.svelte";

  interface Props {
    users: User[];
    sigils: Sigil[];
    onclose: () => void;
    /** Shows a user in the list, when the sign-in name is already used. */
    onshow: (user: User) => void;
  }

  let { users, sigils, onclose, onshow }: Props = $props();

  const api = getApi();
  const codex = getCodex();
  const edit = new Edit<Required<NewUser>>({ id: "", name: "", note: "", owner: false, grants: [] }, (value) =>
    api.access.addUser({ ...value, name: value.name.trim(), note: value.note.trim() || undefined }),
  );
  let dialog: CodexEditDialog;
  /** The sign-in name follows the name until the user types their own. */
  let suggesting = true;

  const name = $derived(edit.value.name.trim());
  const refusal = $derived(edit.value.id ? refuseSignInName(edit.value.id, users) : undefined);
  const ready = $derived(
    !!name && !!edit.value.id && !refusal && !refuseHolding(edit.value, {}, { users, sigils }, api.user),
  );
  const preview = $derived.by((): PreviewLine[] => [
    previewAccess(name, edit.value, sigils),
    ...(codex.waitsUntil ? [{ tone: "info" as const, text: `${name} cannot sign in until ${codex.waitsUntil}.` }] : []),
    { tone: "info", text: "Then New sign-in link creates a link that works once, for 24 hours." },
  ]);

  function typeName(value: string): void {
    edit.value.name = value;
    if (suggesting) edit.value.id = runeName(value);
  }

  function typeSignInName(value: string): void {
    edit.value.id = value;
    suggesting = value === "";
  }

  function show(user: User): void {
    dialog.close();
    onshow(user);
  }
</script>

<CodexEditDialog bind:this={dialog} title="Add a user" {edit} {ready} {onclose}>
  <FieldRow>
    <TextField label="Name" autofocus bind:value={() => edit.value.name, typeName} />
    <TextField
      label="Sign-in name"
      hint="It cannot be changed later."
      code
      invalid={!!refusal}
      bind:value={() => edit.value.id, typeSignInName}
    />
  </FieldRow>
  {#if refusal}
    {@const { message, existing } = refusal}
    <Notice tone="red">
      <p>{message}</p>
      {#if existing}<Button onclick={() => show(existing)}>Show {existing.name} in the list</Button>{/if}
    </Notice>
  {/if}
  <TextField label="Note" placeholder="Such as a team or a role" bind:value={edit.value.note} />
  <SigilPicker bind:owner={edit.value.owner} bind:grants={edit.value.grants} {users} {sigils} />
  {#if ready}<ChangePreview lines={preview} />{/if}
</CodexEditDialog>
