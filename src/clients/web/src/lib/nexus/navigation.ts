/** The views in the Nexus sidebar. */
import type { NavGroup } from "#lib/navigation.ts";

export const nexusNavigation: NavGroup[] = [
  { items: [{ label: "Overview", icon: "grid" }] },
  {
    heading: "Sandbox",
    items: [
      { label: "Paths", icon: "folderManaged", href: "/nexus/paths", needs: "view-nexus" },
      { label: "Execution", icon: "execution" },
    ],
  },
  {
    heading: "Animators",
    items: [
      { label: "Soulstones", icon: "soulstone" },
      { label: "Portals", icon: "portal" },
    ],
  },
  {
    heading: "Access",
    items: [
      { label: "Users", icon: "user", href: "/nexus/users", needs: "manage-access" },
      { label: "Sigils", icon: "sigil", href: "/nexus/sigils", needs: "view-nexus" },
    ],
  },
];
