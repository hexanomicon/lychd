<!-- @component Grouped navigation links. Marks the current view and shows planned views as unavailable. -->
<script lang="ts">
  import type { NavGroup } from "#lib/navigation.ts";
  import Icon from "#lib/components/controls/Icon.svelte";

  interface Props {
    groups: NavGroup[];
    /** Path of the open page, used to mark the current item. */
    pathname: string;
    /** Show only the icons. */
    collapsed: boolean;
    size?: "large" | "small";
  }

  let { groups, pathname, collapsed, size = "small" }: Props = $props();

  const isCurrent = (href: string | undefined): boolean =>
    href !== undefined && (pathname === href || pathname.startsWith(`${href}/`));
</script>

{#each groups as { heading, items } (heading)}
  {#if heading && !collapsed}<p class="heading {size}" aria-hidden="true">{heading}</p>{/if}
  <ul class={[size, { collapsed }]} aria-label={heading}>
    {#each items as { label, icon, href, attention } (label)}
      <li>
        <a
          {href}
          role={href ? undefined : "link"}
          aria-current={isCurrent(href) ? "page" : undefined}
          aria-disabled={href ? undefined : "true"}
          aria-label={collapsed ? label : undefined}
          title={href ? [collapsed && label, attention].filter((text) => text).join(": ") : `${label} is not built yet`}
        >
          <Icon name={icon} />
          {#if !collapsed}<span>{label}</span>{/if}
          {#if attention}<i></i>{/if}
        </a>
      </li>
    {/each}
  </ul>
{/each}

<style>
  ul {
    list-style: none;
  }

  a {
    position: relative;
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 2px;
    padding: 8px 10px;
    border-radius: var(--radius);
  }

  .large a {
    gap: 12px;
    padding: 10px;
    font-size: var(--size-nav);
  }

  a[href]:hover {
    background: var(--surface-raised);
  }

  a[aria-current] {
    background: var(--surface-selected);
    box-shadow: inset 2px 0 0 var(--accent);
  }

  a[aria-disabled] {
    color: var(--text-dim);
    cursor: default;
  }

  /* The dot of a view that needs attention. The title of the link says why. */
  i {
    width: 7px;
    height: 7px;
    margin-left: auto;
    border-radius: 50%;
    background: var(--amber);
  }

  .collapsed i {
    position: absolute;
    top: 4px;
    right: 4px;
  }

  .heading {
    padding: 16px 10px 6px;
    color: var(--text-muted);
    font-size: var(--size-label);
    font-weight: 600;
    letter-spacing: 1px;
    text-transform: uppercase;
  }

  .heading.large {
    margin-top: 10px;
    border-top: 1px solid var(--line);
    font-size: var(--size-small);
    font-weight: 400;
    letter-spacing: normal;
    text-transform: none;
  }
</style>
