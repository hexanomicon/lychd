<!-- @component Chooses whether a permission covers everything or only named projects or workflows. -->
<script lang="ts">
  import type { Scope } from "#lib/api/access.ts";
  import SelectField from "#lib/components/controls/SelectField.svelte";

  interface Props {
    /** The permission it belongs to. */
    label: string;
    kind: "projects" | "workflows";
    /** Everything the permission can name. */
    items: string[];
    scope: Scope;
  }

  let { label, kind, items, scope = $bindable() }: Props = $props();

  const named = $derived(scope === "all" ? [] : scope);
  // An item that no longer exists stays in the list, so it can be taken out.
  const choices = $derived([...new Set([...items, ...named])]);

  function choose(item: string, chosen: boolean): void {
    scope = choices.filter((each) => (each === item ? chosen : named.includes(each)));
  }
</script>

<SelectField
  label="Covers"
  aria-label="{label} covers"
  options={[
    { value: "all", label: `All ${kind}` },
    { value: "named", label: `Only named ${kind}` },
  ]}
  bind:value={() => (scope === "all" ? "all" : "named"), (choice) => (scope = choice === "all" ? "all" : [])}
/>
{#if scope !== "all"}
  <div role="group" aria-label="{label}: {kind}">
    {#each choices as item (item)}
      <label>
        <input type="checkbox" bind:checked={() => named.includes(item), (chosen) => choose(item, chosen)} />
        {item}
      </label>
    {/each}
  </div>
{/if}

<style>
  div {
    display: flex;
    flex-wrap: wrap;
    gap: 6px 16px;
  }

  label {
    display: flex;
    align-items: center;
    gap: 7px;
    cursor: pointer;
  }

  input {
    accent-color: var(--accent);
  }
</style>
