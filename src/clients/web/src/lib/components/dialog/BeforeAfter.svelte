<!-- @component Two values side by side: the one in force and the one that replaces it. -->
<script lang="ts">
  import Icon from "#lib/components/controls/Icon.svelte";

  interface Props {
    before: string;
    after: string;
    labels?: [before: string, after: string];
  }

  let { before, after, labels = ["Now", "After"] }: Props = $props();
</script>

<dl>
  <div><dt class="caption">{labels[0]}</dt><dd>{before}</dd></div>
  <Icon name="arrow" />
  <div class="after"><dt class="caption">{labels[1]}</dt><dd>{after}</dd></div>
</dl>

<style>
  dl {
    display: grid;
    grid-template-columns: 1fr 16px 1fr;
    align-items: center;
    gap: 8px;
    color: var(--text-dim);
  }

  div {
    align-self: stretch;
    padding: 8px 10px;
    border: 1px solid var(--line);
    border-radius: var(--radius);
    background: var(--surface-card);
  }

  .after {
    border-color: var(--accent-line);
    background: var(--accent-bg);
  }

  dd {
    overflow-wrap: anywhere;
    color: var(--text);
  }
</style>
