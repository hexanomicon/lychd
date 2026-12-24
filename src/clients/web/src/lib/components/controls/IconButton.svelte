<!-- @component A button that shows only an icon. `label` names it for screen readers and as a tooltip. -->
<script lang="ts">
  import type { HTMLButtonAttributes } from "svelte/elements";
  import Icon from "./Icon.svelte";
  import type { IconName } from "./icons.ts";

  interface Props extends HTMLButtonAttributes {
    icon: IconName;
    label: string;
  }

  let { icon, label, ...rest }: Props = $props();
</script>

<button type="button" aria-label={label} title={label} {...rest}><Icon name={icon} /></button>

<style>
  button {
    display: grid;
    place-items: center;
    padding: 6px;
    border-radius: var(--radius);
    color: var(--text-muted);
  }

  button:hover:not(:disabled) {
    background: var(--surface-raised);
    color: var(--text);
  }

  button:disabled {
    opacity: 0.45;
  }
</style>
