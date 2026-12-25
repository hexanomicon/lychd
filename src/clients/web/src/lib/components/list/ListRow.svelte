<!-- @component A selectable row in a `ListSection`. Its children are the cells after the name. -->
<script lang="ts">
  import type { Snippet } from "svelte";
  import Icon from "#lib/components/controls/Icon.svelte";
  import type { IconName } from "#lib/components/controls/icons.ts";

  interface Props {
    icon: IconName;
    name: string;
    /** The second line, under the name. */
    detail?: string;
    /** Show the second line as code, such as a path. */
    code?: boolean;
    selected: boolean;
    /** Cross the row out, because it is about to be removed. */
    struck?: boolean;
    /** Receives the row's button, so the focus can return to it. */
    onselect: (row: HTMLButtonElement) => void;
    children: Snippet;
  }

  let { icon, name, detail, code = false, selected, struck = false, onselect, children }: Props = $props();
</script>

<tr class={{ selected, struck }}>
  <th scope="row">
    <button
      type="button"
      aria-current={selected ? "true" : undefined}
      onclick={(event) => onselect(event.currentTarget)}
    >
      <span class="icon"><Icon name={icon} /></span>
      <span class="text"><b>{name}</b> {#if detail}<small class={{ code }}>{detail}</small>{/if}</span>
    </button>
  </th>
  {@render children()}
  <td class="end"><Icon name="chevron" /></td>
</tr>

<style>
  tr {
    position: relative;
  }

  tr:hover {
    background: var(--surface-nav);
  }

  .selected,
  .selected:hover {
    background: var(--surface-selected);
    box-shadow: inset 2px 0 0 var(--accent);
  }

  button {
    display: flex;
    align-items: center;
    gap: 11px;
    width: 100%;
    text-align: left;
  }

  /* The button covers the whole row, so a click anywhere selects it. */
  button::after {
    position: absolute;
    inset: 0;
    content: "";
  }

  button:focus-visible {
    outline: none;
  }

  button:focus-visible::after {
    outline: 2px solid var(--accent);
    outline-offset: -2px;
  }

  .icon {
    display: grid;
    flex: none;
    place-items: center;
    width: 30px;
    height: 30px;
    border-radius: var(--radius);
    background: var(--surface-raised);
    color: var(--text-muted);
  }

  .text {
    min-width: 0;
  }

  small {
    display: block;
    overflow-wrap: anywhere;
    color: var(--text-muted);
    font-size: var(--size-small);
  }

  .code {
    font-family: var(--font-mono);
    font-size: var(--size-label);
  }

  .struck b,
  .struck small {
    color: var(--text-dim);
    text-decoration: line-through;
  }

  .end {
    color: var(--text-dim);
  }
</style>
