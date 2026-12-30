<!-- @component Asks for the operator token before Altar opens. -->
<script lang="ts">
  import Button from "#lib/components/controls/Button.svelte";
  import Notice from "#lib/components/controls/Notice.svelte";
  import TextField from "#lib/components/controls/TextField.svelte";

  interface Props {
    /** Whether Vessel refused the last token. */
    refused: boolean;
    onsubmit: (token: string) => void;
  }

  let { refused, onsubmit }: Props = $props();

  let token = $state("");

  function submit(event: SubmitEvent): void {
    event.preventDefault();
    if (token.trim()) onsubmit(token.trim());
  }
</script>

<main>
  <form onsubmit={submit}>
    <h1>Altar</h1>
    <TextField
      label="Operator token"
      type="password"
      autofocus
      invalid={refused}
      hint="The value of SERVER__WEB__NEXUS_OPERATOR_TOKEN that Vessel started with."
      bind:value={token}
    />
    {#if refused}<Notice tone="red"><p>Vessel refused this token.</p></Notice>{/if}
    <Button type="submit" variant="primary" disabled={!token.trim()}>Open Altar</Button>
  </form>
</main>

<style>
  main {
    display: grid;
    place-items: center;
    height: 100dvh;
    padding: 24px;
  }

  form {
    display: grid;
    gap: 16px;
    width: min(400px, 100%);
  }

  h1 {
    font-family: var(--font-serif);
    font-size: 32px;
    font-weight: 400;
  }
</style>
