<!-- @component Chooses the Owner role and the Sigils of a user, each Sigil with its own end date. -->
<script lang="ts">
  import type { Grant, Sigil, User } from "#lib/api/access.ts";
  import { getApi } from "#lib/api/context.ts";
  import CheckRow from "#lib/components/controls/CheckRow.svelte";
  import Notice from "#lib/components/controls/Notice.svelte";
  import TextField from "#lib/components/controls/TextField.svelte";
  import { isoDay } from "#lib/format.ts";
  import { type OwnerCandidate, refuseGrant, refuseOwner } from "../rules.ts";

  interface Props {
    owner: boolean;
    grants: Grant[];
    /** The user, with what they hold without this edit. It is empty for a new user. */
    held?: OwnerCandidate;
    users: User[];
    sigils: Sigil[];
  }

  let { owner = $bindable(), grants = $bindable(), held = {}, users, sigils }: Props = $props();

  const actor = getApi().user;

  /** Choose a Sigil. One that the user already holds comes back with its end date. */
  function choose(sigil: string, chosen: boolean): void {
    const others = grants.filter((grant) => grant.sigil !== sigil);
    const known = [held.draft, held.active].flatMap((holding) => holding?.grants ?? []);
    grants = chosen ? [...others, known.find((grant) => grant.sigil === sigil) ?? { sigil }] : others;
  }

  function endOn(sigil: string, until: string | undefined): void {
    grants = grants.map((grant) => (grant.sigil === sigil ? { ...grant, until: until || undefined } : grant));
  }
</script>

<fieldset>
  <legend class="caption">Sigils</legend>
  <div class="list">
    <CheckRow
      label="Owner"
      description="Everything, including managing access. A role, not a Sigil."
      fixedReason={refuseOwner(!owner, held, users, actor)}
      bind:checked={owner}
    />
    {#each sigils as { id, name, summary } (id)}
      {@const grant = grants.find(({ sigil }) => sigil === id)}
      {@const refusal = refuseGrant(grant ?? { sigil: id }, held, sigils, actor)}
      <CheckRow
        label={name}
        description={summary}
        fixedReason={grant ? undefined : refusal}
        bind:checked={() => !!grant, (chosen) => choose(id, chosen)}
      >
        <div class="until">
          <TextField
            label="Until"
            aria-label="{name} until"
            type="date"
            min={isoDay(new Date())}
            invalid={!!refusal}
            bind:value={() => grant?.until ?? "", (until) => endOn(id, until)}
          />
          <small>Optional. The access ends by itself after this day.</small>
        </div>
        {#if refusal}<Notice tone="red"><p>{refusal}</p></Notice>{/if}
      </CheckRow>
    {/each}
  </div>
</fieldset>

<style>
  fieldset {
    min-width: 0;
    border: 0;
  }

  legend {
    margin-bottom: 7px;
  }

  .list {
    overflow: hidden;
    border: 1px solid var(--line);
    border-radius: var(--radius);
    background: var(--surface-card);
  }

  .until {
    display: flex;
    flex-wrap: wrap;
    align-items: end;
    gap: 6px 12px;
  }

  small {
    padding-bottom: 9px;
    color: var(--text-muted);
    font-size: var(--size-small);
  }
</style>
