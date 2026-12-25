<!-- @component Creates a Sigil, or changes what one allows. A new Sigil can start as a copy of another. -->
<script lang="ts" module>
  import type { Access, Sigil, SigilRequest } from "#lib/api/access.ts";

  /** The fields as the user sees them, before they become a request. */
  type SigilForm = Required<Omit<SigilRequest, "id">>;
</script>

<script lang="ts">
  import { untrack } from "svelte";
  import { getApi } from "#lib/api/context.ts";
  import Button from "#lib/components/controls/Button.svelte";
  import FieldRow from "#lib/components/controls/FieldRow.svelte";
  import Notice from "#lib/components/controls/Notice.svelte";
  import SelectField from "#lib/components/controls/SelectField.svelte";
  import TextField from "#lib/components/controls/TextField.svelte";
  import { getCodex } from "#lib/nexus/codex/codex.svelte.ts";
  import { Edit } from "#lib/state/edit.svelte.ts";
  import AccessEditDialog from "../AccessEditDialog.svelte";
  import { accessAfterDraft, refuseAccess, refuseSigilName, sameAccess } from "../rules.ts";
  import { describeHolders, previewSigil } from "../wording.ts";
  import PermissionChecklist from "./PermissionChecklist.svelte";

  interface Props {
    /** The Sigil to change. Without it, the dialog creates one. */
    sigil?: Sigil;
    /** Id of the Sigil that a new one starts from. */
    copyOf?: string;
    sigils: Sigil[];
    onclose: () => void;
    /** Shows a Sigil in the list, when the name is already used. */
    onshow: (sigil: Sigil) => void;
  }

  let { sigil, copyOf = "", sigils, onclose, onshow }: Props = $props();

  const api = getApi();
  const codex = getCodex();
  const accessFrom = (id: string): Access => accessAfterDraft(sigils.find((each) => each.id === id) ?? {});
  const original = untrack(() => sigil && { ...(sigil.draftText ?? sigil), access: accessAfterDraft(sigil) });
  const edit = new Edit<SigilForm>(
    untrack(() => ({
      name: original?.name ?? "",
      summary: original?.summary ?? "",
      access: original?.access ?? accessFrom(copyOf),
    })),
    (value) => api.access.saveSigil(toRequest(value)),
  );
  let source = $state(untrack(() => copyOf));
  let dialog: AccessEditDialog;

  const request = $derived(toRequest(edit.value));
  const nameRefusal = $derived(request.name ? refuseSigilName(request, sigils) : undefined);
  const accessRefusal = $derived(refuseAccess(request.access, sigil ?? {}, api.user));
  const changed = $derived(
    !original ||
      request.name !== original.name ||
      request.summary !== original.summary ||
      !sameAccess(request.access, original.access),
  );

  function toRequest({ name, summary, access }: SigilForm): SigilRequest {
    return { id: sigil?.id, name: name.trim(), summary: summary.trim() || undefined, access };
  }

  function startFrom(id: string): void {
    source = id;
    edit.value.access = accessFrom(id);
  }

  function show(existing: Sigil): void {
    dialog.close();
    onshow(existing);
  }
</script>

<AccessEditDialog
  bind:this={dialog}
  title={original ? `Edit ${original.name}` : "New Sigil"}
  {edit}
  ready={!!request.name && changed && !nameRefusal && !accessRefusal}
  change={{ sigil: sigil?.id ?? "", access: request.access }}
  preview={previewSigil(sigil, request, !!codex.waitsUntil)}
  {onclose}
>
  <FieldRow>
    <TextField label="Name" autofocus={!sigil} invalid={!!nameRefusal} bind:value={edit.value.name} />
    {#if sigil}
      <TextField label="Held by" readonly value={describeHolders(sigil.heldBy)} />
    {:else}
      <SelectField
        label="Start from"
        options={[{ value: "", label: "Nothing" }, ...sigils.map(({ id, name }) => ({ value: id, label: name }))]}
        bind:value={() => source, startFrom}
      />
    {/if}
  </FieldRow>
  {#if nameRefusal}
    {@const { message, existing } = nameRefusal}
    <Notice tone="red">
      <p>{message}</p>
      {#if existing}<Button onclick={() => show(existing)}>Show {existing.name} in the list</Button>{/if}
    </Notice>
  {/if}
  <TextField label="Summary" placeholder="One line that tells it apart" bind:value={edit.value.summary} />
  <!-- Another start gives another checklist, with the areas of that Sigil unfolded. -->
  {#key source}
    <PermissionChecklist bind:access={edit.value.access} held={sigil} original={original?.access} />
  {/key}
  {#if request.name && !Object.keys(request.access).length}<Notice tone="red"><p>{accessRefusal}</p></Notice>{/if}
</AccessEditDialog>
