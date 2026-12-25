<!-- @component A value to copy. It starts selected, because a browser can refuse to copy. -->
<script lang="ts">
  import Button from "./Button.svelte";
  import TextField from "./TextField.svelte";

  let { label, value }: { label: string; value: string } = $props();

  let result = $state<string>();

  async function copy(): Promise<void> {
    try {
      // Browsers offer the clipboard only on secure addresses.
      await navigator.clipboard.writeText(value);
      result = "Copied.";
    } catch {
      result = "The browser did not allow copying. Select the text and copy it yourself.";
    }
  }
</script>

<div>
  <TextField {label} code readonly autofocus {value} onfocus={(event) => event.currentTarget.select()} />
  <Button onclick={copy}>Copy</Button>
</div>
<p role="status">{result}</p>

<style>
  div {
    display: grid;
    grid-template-columns: 1fr auto;
    align-items: end;
    gap: 8px;
  }

  p {
    color: var(--text-muted);
    font-size: var(--size-small);
  }
</style>
