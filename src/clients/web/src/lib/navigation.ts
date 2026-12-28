/** Navigation types, and the destinations in Altar's global navigation. */
import type { IconName } from "./components/controls/icons.ts";

export interface NavItem {
  label: string;
  icon: IconName;
  /** Where the item leads. An item without one is a planned view and shows as unavailable. */
  href?: string;
}

export interface NavGroup {
  heading?: string;
  items: NavItem[];
}

export const altarNavigation: NavGroup[] = [
  {
    items: [
      { label: "Bridge", icon: "bridge" },
      { label: "Atlas", icon: "atlas" },
      { label: "Loom", icon: "loom" },
      { label: "Orb", icon: "orb" },
      { label: "Nexus", icon: "nexus", href: "/nexus" },
    ],
  },
  {
    heading: "Pinned apps",
    items: [
      { label: "Scavenger", icon: "scavenger" },
      { label: "Atelier", icon: "atelier" },
      { label: "Applications", icon: "grid" },
    ],
  },
];
