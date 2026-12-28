<!-- @component A titled table of `ListRow` items. -->
<script lang="ts">
  import type { Snippet } from "svelte";

  interface Column {
    label: string;
    /** Give the column more room, for several chips or names. */
    wide?: boolean;
    /** Hide the column when space is short. Its cells need the class `secondary` as well. */
    secondary?: boolean;
  }

  interface Props {
    title: string;
    /** Leave the title out when the page title already says the same. Screen readers still get it. */
    untitled?: boolean;
    /** The columns after the first. Their cells are the children of each `ListRow`. */
    columns: Column[];
    /** Heading of the first column, which holds the name. */
    nameColumn: string;
    /** A note or a button beside the title. */
    aside?: Snippet;
    /** Shown instead of the rows when there are none. */
    empty?: string;
    children?: Snippet;
  }

  let { title, untitled = false, columns, nameColumn, aside, empty, children }: Props = $props();
</script>

<section aria-label={title}>
  {#if !untitled}
    <header>
      <h2>{title}</h2>
      <hr />
      {@render aside?.()}
    </header>
  {/if}
  <table>
    <thead>
      <tr class="caption">
        <th scope="col">{nameColumn}</th>
        {#each columns as { label, wide, secondary } (label)}
          <th scope="col" class={[wide ? "wide" : "narrow", { secondary }]}>{label}</th>
        {/each}
        <th class="end" aria-hidden="true"></th>
      </tr>
    </thead>
    <tbody>
      {#if empty}<tr><td colspan={columns.length + 2}>{empty}</td></tr>{/if}
      {@render children?.()}
    </tbody>
  </table>
</section>

<style>
  section {
    container-type: inline-size;
    margin-top: 20px;
  }

  header {
    display: flex;
    align-items: center;
    gap: 14px;
    min-height: 34px;
    margin-bottom: 8px;
    color: var(--text-muted);
    font-size: var(--size-small);
  }

  h2 {
    color: var(--text);
    font-family: var(--font-serif);
    font-size: var(--size-heading);
    font-weight: 400;
    white-space: nowrap;
  }

  hr {
    flex: 1;
    border: 0;
    border-top: 1px solid var(--line);
  }

  table {
    width: 100%;
    border-collapse: collapse;
    table-layout: fixed;
  }

  th {
    padding: 0 10px 7px;
    border-bottom: 1px solid var(--line);
    text-align: left;
  }

  .narrow {
    width: 136px;
  }

  .wide {
    width: 200px;
  }

  .end {
    width: 28px;
  }

  tbody :global(:is(th, td)) {
    padding: 6px 10px;
    border-bottom: 1px solid var(--line-soft);
    font-weight: 400;
  }

  @container (max-width: 640px) {
    table :global(.secondary) {
      display: none;
    }

    .wide {
      width: 160px;
    }
  }
</style>
