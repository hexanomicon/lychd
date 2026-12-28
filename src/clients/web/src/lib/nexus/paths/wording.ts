/** The words and colours Paths uses for access and status. */
import type { EnforcementLayer, PathAccess, PathEntry, PathsSnapshot, PathStatus } from "#lib/api/paths.ts";
import type { ChipTone } from "#lib/components/controls/chip.ts";
import type { PreviewLine } from "#lib/components/dialog/change-preview.ts";
import { isDirectory, parentRule, type PathRule } from "./rules.ts";

interface Label {
  text: string;
  tone: ChipTone;
}

export const accessText: Record<PathAccess, string> = {
  "read-only": "Read only",
  "read-write": "Read and write",
  closed: "Closed",
};

export const statusLabels: Record<PathStatus, Label & { meaning?: string }> = {
  active: { text: "Active", tone: "green" },
  missing: { text: "Missing", tone: "amber", meaning: "The rule is active, but nothing exists at this path." },
  staged: { text: "Staged", tone: "violet", meaning: "This change waits in the draft until the host applies it." },
  "removal-staged": {
    text: "Removal staged",
    tone: "violet",
    meaning: "This path stays shared until the host applies the draft.",
  },
  "restart-required": {
    text: "Restart required",
    tone: "amber",
    meaning: "This change is saved and takes effect when Vessel restarts.",
  },
  "out-of-date": {
    text: "Out of date",
    tone: "red",
    meaning: "The host refused the draft, because the active Codex changed after this was staged.",
  },
  "built-in": { text: "Built in", tone: "neutral" },
};

export const enforcementLabels: Record<PathsSnapshot["enforcement"]["state"], Label> = {
  verified: { text: "Verified", tone: "green" },
  unverified: { text: "Unverified", tone: "amber" },
  unavailable: { text: "Unavailable", tone: "red" },
};

export const layerLabels: Record<EnforcementLayer["state"], Label> = {
  active: { text: "Active", tone: "green" },
  unverified: { text: "Unverified", tone: "amber" },
  "not-configured": { text: "Not configured", tone: "neutral" },
  "not-used": { text: "Not used", tone: "neutral" },
};

/** Say in plain words what an access mode lets Vessel and its jobs do with a path. */
function describeAccess(path: string, access: PathAccess): string {
  const target = isDirectory(path) ? "files in this folder and its subfolders" : "this file";
  switch (access) {
    case "read-only":
      return `Vessel and its jobs can read ${target}. They cannot change anything.`;
    case "read-write":
      return `Vessel and its jobs can read, create, change and delete ${target}.`;
    case "closed":
      return `Vessel and its jobs cannot open ${target}.`;
  }
}

/** Say how an access mode relates to the rule on the directory above. */
function describeParent(access: PathAccess, parent: PathRule): string {
  return parent.access === access
    ? `${parent.path} already gives the same access.`
    : `Overrides the ${accessText[parent.access].toLowerCase()} access inherited from ${parent.path}.`;
}

/**
 * Say which access a path has without a rule of its own.
 * @param resolvedPath Absolute path to describe.
 * @param rules The rules that remain.
 */
export function describeWithoutRule(resolvedPath: string, rules: PathRule[]): string {
  const parent = parentRule(resolvedPath, rules);
  return parent ? `${accessText[parent.access]}, through ${parent.path}` : "Not shared";
}

/**
 * Explain what a rule allows, including how it relates to the directory above it.
 * @param rule The rule to explain.
 * @param rules The rules it applies next to.
 */
export function explainRule(rule: PathRule, rules: PathRule[]): PreviewLine[] {
  const parent = parentRule(rule.resolvedPath, rules);
  return [
    { tone: "good", text: describeAccess(rule.path, rule.access) },
    ...(parent ? [{ tone: "info" as const, text: describeParent(rule.access, parent) }] : []),
  ];
}

/** Say who uses a path, and what may stop working when it loses access. */
export const explainWithdrawal = ({ usedBy }: PathEntry): PreviewLine[] => [
  { tone: "info", text: `Used by: ${usedBy.join(", ")}.` },
  {
    tone: "warning",
    text: "A running job that still holds the old access is stopped, unless the launcher confirms that the access is gone.",
  },
  {
    tone: "warning",
    text: "Loom marks workflow steps that need the old access as unavailable until the path is shared again.",
  },
];
