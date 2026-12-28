<!-- @component A decorative line icon. The control around it carries the accessible name. -->
<script lang="ts">
  import { icons, type IconName } from "./icons.ts";

  let { name }: { name: IconName } = $props();
</script>

<svg viewBox="0 0 24 24" aria-hidden="true"><path d={icons[name]} /></svg>

<style>
  svg {
    flex: none;
    width: 16px;
    height: 16px;
    fill: none;
    stroke: currentColor;
    stroke-width: 1.7;
    stroke-linecap: round;
    stroke-linejoin: round;
  }
</style>
