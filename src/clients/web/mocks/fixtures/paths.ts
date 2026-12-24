/** Sample path rules, matching the Paths mockups. */
import type { EnforcementLayer, PathEntry, ShareRequest } from "#lib/api/paths.ts";
import { HOME } from "./files.ts";

export const LOADED_AT = "2026-12-11T10:12:00";

/** The rules the operator set, by absolute path. Nothing exists at Drafts, so it shows as missing. */
export const operatorRules: Record<string, ShareRequest> = {
  [`${HOME}/Documents/Contracts/`]: { path: "~/Documents/Contracts/", access: "read-only" },
  [`${HOME}/Old/Drafts/`]: { path: "~/Old/Drafts/", access: "read-only" },
  [`${HOME}/Projects/`]: { path: "~/Projects/", access: "read-only" },
  [`${HOME}/Projects/site/`]: { path: "~/Projects/site/", access: "read-write" },
};

const lychdPath = (entry: Pick<PathEntry, "name" | "path" | "access" | "fixedReason"> & Partial<PathEntry>): PathEntry => ({
  resolvedPath: entry.path.replace("~", HOME),
  owner: "lychd",
  status: "built-in",
  mountedIn: ["Vessel"],
  usedBy: ["Vessel service", "All jobs"],
  setting: "Deployment",
  loadedAt: LOADED_AT,
  ...entry,
});

export const lychdPaths: PathEntry[] = [
  lychdPath({
    name: "Workspace",
    path: "~/.local/share/lychd/lab/",
    access: "read-write",
    fixedReason: "The agent always needs a place to write its own work.",
  }),
  lychdPath({
    name: "Settings (Codex)",
    path: "~/.config/lychd/",
    access: "read-only",
    writeProtected: true,
    fixedReason: "The agent must not change the settings that limit it.",
  }),
  lychdPath({
    name: "Models",
    path: "~/models/",
    mountPath: "/models/",
    access: "read-only",
    mountedIn: ["Vessel", "qwen (Soulstone)"],
    usedBy: ["Vessel service", "Soulstones"],
    setting: "models_dir",
    fixedReason: "Soulstones load their model files from here.",
  }),
  lychdPath({
    name: "Cache",
    path: "~/.cache/lychd/",
    access: "read-only",
    fixedReason: "LychD manages the files it can create again.",
  }),
  lychdPath({
    name: "Database",
    path: "~/.local/share/lychd/postgres/",
    access: "closed",
    mountedIn: ["PostgreSQL"],
    usedBy: ["PostgreSQL"],
    fixedReason: "It holds the managed PostgreSQL data files. Writing to them directly could corrupt the database.",
  }),
  lychdPath({
    name: "Extensions",
    path: "~/.local/share/lychd/extensions/",
    access: "closed",
    mountedIn: [],
    usedBy: ["LychD"],
    fixedReason: "It holds the installed extensions.",
  }),
];

export const enforcementLayers: EnforcementLayer[] = [
  { name: "Vessel checks", state: "active" },
  { name: "Coffin", state: "not-configured" },
  { name: "Container", state: "unverified" },
];
