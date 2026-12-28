<!-- @component A labelled choice from a short list. -->
<script lang="ts" generics="T extends string">
  import type { HTMLSelectAttributes } from "svelte/elements";

  interface Props extends HTMLSelectAttributes {
    label: string;
    options: { value: T; label: string }[];
    value: T;
  }

  let { label, options, value = $bindable(), ...rest }: Props = $props();
  const id = $props.id();
</script>

<div>
  <label for={id} class="caption">{label}</label>
  <select {id} bind:value {...rest}>
    {#each options as option (option.value)}<option value={option.value}>{option.label}</option>{/each}
  </select>
</div>

<style>
  label {
    display: block;
    margin-bottom: 7px;
  }

  select {
    width: 100%;
    padding: 9px 11px;
    border: 1px solid var(--line-strong);
    border-radius: var(--radius);
    background: var(--surface-input);
  }
</style>
