<!-- @component Warns that a view may be out of date, because Reactor does not report changes. -->
<script lang="ts">
  import Notice from "#lib/components/controls/Notice.svelte";
  import { getCodex } from "./codex.svelte.ts";

  let { view }: { view: string } = $props();

  const codex = getCodex();
</script>

{#if codex.status.data?.reactor === "unreachable"}
  <Notice tone="amber">
    <p>
      <b>Reactor Unreachable.</b> {view} shows the last known state and cannot confirm that a change took effect.
    </p>
  </Notice>
{/if}
