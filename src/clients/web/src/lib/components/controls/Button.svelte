<!-- @component A text button, or a link that looks like one. -->
<script lang="ts">
  import type { HTMLButtonAttributes } from "svelte/elements";

  interface Props extends HTMLButtonAttributes {
    variant?: "plain" | "primary" | "danger";
    /** Where it leads. A button without it acts in place. */
    href?: string;
  }

  let { variant = "plain", href, children, ...rest }: Props = $props();
</script>

{#if href}
  <a {href} class={variant}>{@render children?.()}</a>
{:else}
  <button type="button" class={variant} {...rest}>{@render children?.()}</button>
{/if}

<style>
  a,
  button {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 7px;
    padding: 6px 12px;
    border: 1px solid var(--line);
    border-radius: var(--radius);
    background: var(--surface-raised);
    font-weight: 600;
    white-space: nowrap;
  }

  a:hover,
  button:hover:not(:disabled) {
    border-color: var(--line-strong);
  }

  button:disabled {
    opacity: 0.4;
  }

  .primary {
    border-color: var(--accent-fill);
    background: var(--accent-fill);
    color: #fff;
  }

  .danger {
    border-color: var(--red-line);
    background: var(--red-bg);
    color: var(--red);
  }
</style>
