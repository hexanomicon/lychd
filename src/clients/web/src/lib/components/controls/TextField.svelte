<!-- @component A labelled text input with an optional hint. -->
<script lang="ts">
  import type { HTMLInputAttributes } from "svelte/elements";

  interface Props extends HTMLInputAttributes {
    label: string;
    hint?: string;
    /** Show the value as code, such as a path. */
    code?: boolean;
    /** Mark the value as refused. Explain why beside the field. */
    invalid?: boolean;
  }

  let { label, hint, code = false, invalid = false, value = $bindable(), ...rest }: Props = $props();
  const id = $props.id();
</script>

<div>
  <label for={id} class="caption">{label}</label>
  <input
    {id}
    class={{ code }}
    type="text"
    autocomplete="off"
    spellcheck="false"
    aria-invalid={invalid}
    aria-describedby={hint ? `${id}-hint` : undefined}
    bind:value
    {...rest}
  />
  {#if hint}<p id="{id}-hint">{hint}</p>{/if}
</div>

<style>
  label {
    display: block;
    margin-bottom: 7px;
  }

  input {
    width: 100%;
    padding: 9px 11px;
    border: 1px solid var(--line-strong);
    border-radius: var(--radius);
    background: var(--surface-input);
  }

  .code {
    font-family: var(--font-mono);
  }

  input[aria-invalid="true"] {
    border-color: var(--red-line);
  }

  p {
    margin-top: 6px;
    color: var(--text-muted);
    font-size: var(--size-small);
  }
</style>
