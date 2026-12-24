<!-- @component A short status label. `dot` marks a state that can change. -->
<script lang="ts">
  import type { ChipTone } from "./chip.ts";

  let { text, tone = "neutral", dot = false }: { text: string; tone?: ChipTone; dot?: boolean } = $props();
</script>

<span class={[tone, { dot }]}>{text}</span>

<style>
  span {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 2px 9px;
    border: 1px solid var(--line);
    border-radius: var(--radius-pill);
    background: var(--surface-raised);
    color: var(--text-muted);
    font-size: var(--size-label);
    font-weight: 600;
    white-space: nowrap;
  }

  .dot::before {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: currentColor;
    content: "";
  }

  .green {
    border-color: var(--green-line);
    background: var(--green-bg);
    color: var(--green);
  }

  .amber {
    border-color: var(--amber-line);
    background: var(--amber-bg);
    color: var(--amber);
  }

  .red {
    border-color: var(--red-line);
    background: var(--red-bg);
    color: var(--red);
  }

  .blue {
    border-color: var(--blue-line);
    background: var(--blue-bg);
    color: var(--blue);
  }

  .violet {
    border-color: var(--accent-line);
    background: var(--accent-bg);
    color: var(--accent-text);
  }
</style>
