/** The mock Paths API. It stages or saves changes to the mock Codex, as Vessel will. */
import type { StagedChange } from "#lib/api/codex.ts";
import type { PathEntry, PathsApi, PathsSnapshot, ShareRequest } from "#lib/api/paths.ts";
import { asKind, expandHome, nameOf, refusalFor, shortenHome } from "#lib/nexus/paths/rules.ts";
import { accessText, describeWithoutRule } from "#lib/nexus/paths/wording.ts";
import { type DraftPart, type Entries, saveEntry } from "./codex.ts";
import { isFolder, listFolder, pathExists } from "./files.ts";
import { HOME } from "./fixtures/files.ts";
import { enforcementLayers, LOADED_AT, lychdPaths, operatorRules } from "./fixtures/paths.ts";
import type { Scenario } from "./scenarios.ts";
import { createStore } from "./store.ts";

/** Path rules by absolute path. */
type Rules = Record<string, ShareRequest>;

const store = createStore<Entries<ShareRequest>>("altar-mock-paths", { active: operatorRules, pending: {} });

/** The rules once every pending change is applied. */
function rulesAfter({ active, pending }: Entries<ShareRequest>): Rules {
  const result = { ...active };
  for (const [path, { value }] of Object.entries(pending)) {
    if (value) result[path] = value;
    else delete result[path];
  }
  return result;
}

/** Say which access a path has under a set of rules. */
function accessUnder(rules: Rules, resolvedPath: string): string {
  const rule = rules[resolvedPath];
  if (!rule) {
    const others = Object.entries(rules).map(([key, value]) => ({ ...value, resolvedPath: key }));
    return describeWithoutRule(resolvedPath, others);
  }
  return rule.mountPath ? `${accessText[rule.access]}, mounted at ${rule.mountPath}` : accessText[rule.access];
}

/** Describe every path change in the draft. The absolute path identifies the change. */
function stagedChanges(saved: Entries<ShareRequest>): StagedChange[] {
  const { active, pending } = saved;
  const planned = rulesAfter(saved);
  return Object.entries(pending)
    .filter(([, { codex }]) => codex !== "restart-required")
    .map(([resolvedPath, { value, at, by }]) => ({
      id: resolvedPath,
      view: "Paths",
      subject: (value ?? active[resolvedPath])?.path ?? resolvedPath,
      before: accessUnder(active, resolvedPath),
      after: accessUnder(planned, resolvedPath),
      stagedAt: at,
      stagedBy: by,
      needs: "edit-sandbox",
    }));
}

export const pathsDraft: DraftPart = {
  staged: () => stagedChanges(store.read()),
  discard(changeId) {
    const saved = store.read();
    delete saved.pending[changeId];
    store.write(saved);
  },
};

/** Combine the active rules with the pending changes into the rows of the list. */
function operatorPaths(saved: Entries<ShareRequest>): PathEntry[] {
  const changes = new Map(stagedChanges(saved).map((change) => [change.id, change]));

  // Active rules win here, so a pending change never hides the access in force.
  return Object.entries({ ...rulesAfter(saved), ...saved.active })
    .map(([resolvedPath, { path, access, mountPath }]): PathEntry => {
      const waiting = saved.pending[resolvedPath];
      const staged = waiting?.value;
      const isRemoval = waiting?.codex === "staged" && !staged;
      return {
        name: nameOf(path),
        path,
        resolvedPath,
        mountPath: staged ? staged.mountPath : mountPath,
        owner: "operator",
        access,
        stagedAccess: saved.active[resolvedPath] && staged?.access,
        status: isRemoval ? "removal-staged" : (waiting?.codex ?? (pathExists(resolvedPath) ? "active" : "missing")),
        change: changes.get(resolvedPath),
        mountedIn: ["Vessel"],
        usedBy: ["Vessel service", "All jobs"],
        setting: access === "read-write" ? "work_sources" : "library_sources",
        loadedAt: LOADED_AT,
      };
    })
    .toSorted((a, b) => a.path.localeCompare(b.path));
}

export function createPathsApi(scenario: Scenario, checkSave: () => void, userName: string): PathsApi {
  const { mode, reactor } = scenario;
  const snapshot = (): PathsSnapshot => {
    const builtIn = lychdPaths.map((entry): PathEntry => {
      if (mode === "locked" || !entry.writeProtected) return entry;
      const warning = "Code running in Vessel can change its own settings.";
      return { ...entry, access: "read-write", warning, fixedReason: undefined };
    });
    return {
      home: HOME,
      entries: [...operatorPaths(store.read()), ...builtIn],
      enforcement: { state: "unverified", layers: enforcementLayers, checkedAt: new Date().toISOString() },
    };
  };

  /** Save a rule, or remove it when there is none. */
  function save(resolvedPath: string, rule: ShareRequest | undefined): void {
    checkSave();
    const saved = store.read();
    const isSame = (a: ShareRequest, b: ShareRequest): boolean => JSON.stringify(a) === JSON.stringify(b);
    saveEntry(scenario, saved, resolvedPath, rule, userName, isSame);
    store.write(saved);
  }

  return {
    customMounts: true,

    async list() {
      return snapshot();
    },

    async browse(folder, hidden) {
      if (reactor === "unreachable") throw new Error("Reactor lists the folders, and it does not answer.");
      return listFolder(expandHome(folder, HOME), hidden);
    },

    async share({ path, access, mountPath }) {
      const resolved = expandHome(path, HOME);
      const refusal = refusalFor({ path, access, mountPath }, snapshot(), pathExists(resolved));
      if (refusal) throw new Error(refusal.message);

      // One spelling for each path, so that a file never gets two rules.
      const resolvedPath = asKind(resolved, isFolder(resolved) ? "folder" : "file");
      save(resolvedPath, { path: shortenHome(resolvedPath, HOME), access, ...(mountPath && { mountPath }) });
    },

    async stopSharing(resolvedPath) {
      save(resolvedPath, undefined);
    },
  };
}
