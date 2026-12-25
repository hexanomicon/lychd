<!-- @component A button that acts at once, without a dialog. It explains a failure beside itself. -->
<script lang="ts">
  import type { HTMLButtonAttributes } from "svelte/elements";
  import { Edit } from "#lib/state/edit.svelte.ts";
  import Button from "./Button.svelte";
  import Notice from "./Notice.svelte";

  interface Props extends HTMLButtonAttributes {
    /** Rejects when the action failed. */
    action: () => Promise<void>;
  }

  let { action, children, ...rest }: Props = $props();

  const attempt = new Edit(undefined, () => action());
</script>

{#if attempt.error}<Notice tone="red"><p>{attempt.error} Try again.</p></Notice>{/if}
<Button {...rest} onclick={() => attempt.submit()}>{@render children?.()}</Button>
