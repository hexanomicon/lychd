/** Lists the sample filesystem the way Vessel lists the real one. */
import type { FolderEntry, FolderListing } from "#lib/api/paths.ts";
import { files, type Folder } from "./fixtures/files.ts";

const partsOf = (path: string): string[] => path.split("/").filter(Boolean);

/** Find a folder or a file. Resolves to undefined when nothing exists at the path. */
function find(path: string): Folder | null | undefined {
  return partsOf(path).reduce<Folder | null | undefined>((folder, part) => folder?.[part], files);
}

export const pathExists = (path: string): boolean => find(path) !== undefined;

export const isFolder = (path: string): boolean => !!find(path);

export function listFolder(path: string, hidden: boolean): FolderListing | undefined {
  const folder = find(path);
  if (!folder) return undefined;

  const parts = partsOf(path);
  const own = `/${parts.join("/")}`;
  const entries = Object.entries(folder)
    .filter(([name]) => hidden || !name.startsWith("."))
    .map(([name, content]): FolderEntry => {
      return { name, path: `${own === "/" ? "" : own}/${name}`, kind: content ? "folder" : "file" };
    })
    .toSorted((a, b) => b.kind.localeCompare(a.kind) || a.name.localeCompare(b.name));

  return { path: own, parent: parts.length ? `/${parts.slice(0, -1).join("/")}` : null, entries, truncated: false };
}
