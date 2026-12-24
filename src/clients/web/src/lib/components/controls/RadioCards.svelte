<!-- @component A choice between a few options, each with a short explanation. -->
<script lang="ts" generics="T extends string">
  interface Props {
    legend: string;
    options: { value: T; label: string; description: string }[];
    value: T;
  }

  let { legend, options, value = $bindable() }: Props = $props();
  const name = $props.id();
</script>

<fieldset>
  <legend class="caption">{legend}</legend>
  {#each options as option (option.value)}
    <label>
      <input type="radio" {name} value={option.value} bind:group={value} />
      <span><b>{option.label}</b> <small>{option.description}</small></span>
    </label>
  {/each}
</fieldset>

<style>
  fieldset {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
    border: 0;
  }

  legend {
    margin-bottom: 7px;
  }

  label {
    display: flex;
    gap: 8px;
    padding: 10px 12px;
    border: 1px solid var(--line);
    border-radius: var(--radius);
    background: var(--surface-card);
    cursor: pointer;
  }

  label:has(:checked) {
    border-color: var(--accent-line);
    background: var(--accent-bg);
  }

  input {
    flex: none;
    width: 14px;
    height: 14px;
    margin-top: 3px;
    accent-color: var(--accent);
  }

  small {
    display: block;
    color: var(--text-muted);
    font-size: var(--size-small);
  }
</style>
