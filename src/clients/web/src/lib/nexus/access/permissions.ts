/** Every permission by Altar area, and the check that views use before they offer an action. */
import type { Permission, SignedInUser } from "#lib/api/access.ts";
import type { IconName } from "#lib/components/controls/icons.ts";

interface PermissionInfo {
  id: Permission;
  label: string;
  /** What the permission can name, when it can cover less than everything. */
  items?: "projects" | "workflows";
}

interface Area {
  name: string;
  icon: IconName;
  permissions: PermissionInfo[];
}

export const areas: Area[] = [
  { name: "Bridge", icon: "bridge", permissions: [{ id: "use-bridge", label: "Use Bridge" }] },
  {
    name: "Atlas",
    icon: "atlas",
    permissions: [
      { id: "view-projects", label: "View projects", items: "projects" },
      { id: "create-projects", label: "Create projects" },
      { id: "edit-projects", label: "Edit projects", items: "projects" },
    ],
  },
  {
    name: "Loom",
    icon: "loom",
    permissions: [
      { id: "view-workflows", label: "View workflows", items: "workflows" },
      { id: "run-workflows", label: "Run workflows", items: "workflows" },
      { id: "create-workflows", label: "Create workflows" },
      { id: "edit-workflows", label: "Edit workflows", items: "workflows" },
      { id: "approve-steps", label: "Approve steps", items: "workflows" },
    ],
  },
  { name: "Orb", icon: "orb", permissions: [{ id: "view-all-runs", label: "View all runs", items: "workflows" }] },
  {
    name: "Nexus",
    icon: "nexus",
    permissions: [
      { id: "view-nexus", label: "View Nexus" },
      { id: "edit-sandbox", label: "Edit sandbox" },
      { id: "edit-animators", label: "Edit Animators" },
      { id: "switch-soulstones", label: "Switch Soulstones" },
      { id: "force-switch", label: "Force switch" },
      { id: "manage-access", label: "Manage access" },
      { id: "edit-a2a", label: "Edit A2A" },
    ],
  },
  { name: "Applications", icon: "grid", permissions: [{ id: "use-applications", label: "Use applications" }] },
];

/** Every permission, in the order of the areas. */
export const permissions: PermissionInfo[] = areas.flatMap((area) => area.permissions);

const labels = new Map(permissions.map(({ id, label }) => [id, label]));

export const labelOf = (permission: Permission): string => labels.get(permission) ?? permission;

/** Whether a user holds a permission, for everything or for some items. Vessel checks again on every request. */
export const can = ({ owner, access }: SignedInUser, permission: Permission): boolean =>
  owner || permission in access;
