/** How path rules work. The dialogs use them for early feedback, and the mock API for its check on save. */
import type { FolderEntry, PathEntry, PathsSnapshot, ShareRequest } from "#lib/api/paths.ts";

/** What a rule needs to say to be compared with others. */
export type PathRule = Pick<PathEntry, "path" | "resolvedPath" | "access">;

const withoutEnd = (path: string): string => path.replace(/[\\/]+$/, "");

/** Whether a path names a directory, which ends with a separator. */
export const isDirectory = (path: string): boolean => /[\\/]$/.test(path);

/** Write a path as a directory, with a separator at the end. */
export const asDirectory = (path: string): string =>
  isDirectory(path) ? path : `${path}${path.includes("\\") ? "\\" : "/"}`;

/** Write a path the way its kind is written: a directory ends with a separator, and a file does not. */
export const asKind = (path: string, kind: FolderEntry["kind"]): string =>
  kind === "folder" ? asDirectory(path) : withoutEnd(path);

/** Whether a path is absolute or begins with `~`. */
export const isAbsolute = (path: string): boolean => /^(~([\\/]|$)|[\\/]|[A-Za-z]:[\\/])/.test(path);

/** Whether an absolute path is the filesystem root or a whole drive. */
const isRoot = (path: string): boolean => /^([A-Za-z]:)?$/.test(withoutEnd(path));

/** Whether two absolute paths name the same place, with or without a separator at the end. */
export const samePath = (a: string, b: string): boolean => withoutEnd(a) === withoutEnd(b);

/** Whether a rule on `directory` also covers `path`. */
const covers = (directory: string, path: string): boolean =>
  samePath(directory, path) || (isDirectory(directory) && path.startsWith(directory));

/** The last part of a path. */
export const nameOf = (path: string): string => withoutEnd(path).replace(/^.*[\\/]/, "");

/** The directory that holds a path, with a separator at the end. The root is its own directory. */
export const folderOf = (path: string): string => withoutEnd(path).replace(/[^\\/]*$/, "") || path;

/** Replace a leading `~` with the home directory. */
export const expandHome = (path: string, home: string): string => path.replace(/^~(?=[\\/]|$)/, home);

/** Write a path inside the home directory with `~`. */
export const shortenHome = (path: string, home: string): string =>
  covers(`${home}/`, path) ? `~${path.slice(home.length)}` : path;

/** The rules in force now, without paths that exist only in the draft. */
export const rulesInForce = (entries: PathEntry[]): PathEntry[] =>
  entries.filter((entry) => entry.status !== "staged" || entry.stagedAccess);

/** The rules as they will be once the host has applied the draft. */
export const rulesAfterDraft = (entries: PathEntry[]): PathEntry[] =>
  entries
    .filter((entry) => entry.status !== "removal-staged")
    .map((entry) => ({ ...entry, access: entry.stagedAccess ?? entry.access }));

/**
 * Find the rule a path would inherit from.
 * @param resolvedPath Absolute path to look up.
 * @param rules The rules to search.
 * @returns The nearest directory above the path that has a rule, or undefined when there is none.
 */
export function parentRule(resolvedPath: string, rules: PathRule[]): PathRule | undefined {
  return rules
    .filter((rule) => !samePath(rule.resolvedPath, resolvedPath) && covers(rule.resolvedPath, resolvedPath))
    .toSorted((a, b) => b.resolvedPath.length - a.resolvedPath.length)[0];
}

export interface Refusal {
  message: string;
  /** The rule that already does what was asked. */
  existing?: PathEntry;
}

/**
 * Check whether a path can be shared.
 * @param request The path as typed, with the requested access.
 * @param snapshot The current rules.
 * @param exists Whether something exists at the path.
 * @returns Why the request is refused, or undefined when it can be saved.
 */
export function refusalFor(
  { path, access, mountPath }: ShareRequest,
  { entries, home }: PathsSnapshot,
  exists: boolean,
): Refusal | undefined {
  if (!isAbsolute(path)) return { message: "Use an absolute path or one that begins with ~." };
  if (mountPath && !/^\//.test(mountPath)) return { message: "Mount as needs an absolute path." };

  const resolved = expandHome(path, home);
  if (isRoot(resolved)) return { message: "Sharing the whole disk would remove the boundary." };
  if (!exists) return { message: "Nothing exists at this path." };

  const around = entries.filter((entry) => covers(entry.resolvedPath, resolved));
  const closed = around.find((entry) => entry.access === "closed");
  if (closed) return { message: `LychD keeps this path closed. ${closed.fixedReason}` };
  if (access === "read-write" && around.some((entry) => entry.writeProtected)) {
    return { message: "LychD settings stay read-only to the agent." };
  }

  const rules = rulesAfterDraft(entries);
  const existing = rules.find((entry) => samePath(entry.resolvedPath, resolved));
  if (existing?.owner === "lychd") return { message: "LychD sets the access of this path.", existing };
  if (existing?.access === access && (existing.mountPath ?? "") === (mountPath ?? "")) {
    return { message: "This path is already shared with the same access. Nothing would change.", existing };
  }

  // `lychd bind` refuses two mounts at one place. Without a mount path, a path is mounted at its host path.
  const target = mountPath || resolved;
  const occupant = rules.find((entry) => entry !== existing && samePath(entry.mountPath || entry.resolvedPath, target));
  if (occupant) {
    return { message: `${occupant.path} is already mounted at ${target} in containers. Choose another path in Mount as.` };
  }
  return undefined;
}
