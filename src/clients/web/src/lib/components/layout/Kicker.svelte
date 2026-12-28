<!-- @component The small line above a title that says where the reader is. -->
<script lang="ts">
  let { text }: { text: string } = $props();
</script>

<p>{text}</p>

<style>
  p {
    display: flex;
    align-items: center;
    gap: 8px;
    color: var(--text-muted);
    font-family: var(--font-mono);
    font-size: var(--size-label);
  }

  p::before {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: var(--accent);
    content: "";
  }
</style>
