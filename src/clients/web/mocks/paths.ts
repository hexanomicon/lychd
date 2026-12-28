/** The mock Paths API. It stages or saves changes to the mock Codex, as Vessel will. */
import type { StagedChange } from "#lib/api/codex.ts";
import type { PathEntry, PathsApi, PathsSnapshot, ShareRequest } from "#lib/api/paths.ts";
import { asKind, expandHome, nameOf, refusalFor, shortenHome } from "#lib/nexus/paths/rules.ts";
import { accessText, describeWithoutRule } from "#lib/nexus/paths/wording.ts";
import { isFolder, listFolder, pathExists } from "./files.ts";
import { HOME } from "./fixtures/files.ts";
import { enforcementLayers, LOADED_AT, lychdPaths } from "./fixtures/paths.ts";
import type { Scenario } from "./scenarios.ts";
import { type MockCodex, readCodex, writeCodex } from "./session.ts";

/** The rules once the draft is applied. */
function rulesAfter({ rules, draft }: MockCodex): MockCodex["rules"] {
  const result = { ...rules };
  for (const [path, { rule }] of Object.entries(draft)) {
    if (rule) result[path] = rule;
    else delete result[path];
  }
  return result;
}

/** Say which access a path has under a set of rules. */
function accessUnder(rules: MockCodex["rules"], resolvedPath: string): string {
  const rule = rules[resolvedPath];
  if (!rule) {
    const others = Object.entries(rules).map(([key, value]) => ({ ...value, resolvedPath: key }));
    return describeWithoutRule(resolvedPath, others);
  }
  return rule.mountPath ? `${accessText[rule.access]}, mounted at ${rule.mountPath}` : accessText[rule.access];
}

/** Describe every path change in the draft. The absolute path identifies the change. */
export function stagedPathChanges(codex: MockCodex): StagedChange[] {
  const { rules, draft } = codex;
  const planned = rulesAfter(codex);
  return Object.entries(draft).map(([resolvedPath, { rule, stagedAt }]) => ({
    id: resolvedPath,
    view: "Paths",
    subject: (rule ?? rules[resolvedPath])?.path ?? resolvedPath,
    before: accessUnder(rules, resolvedPath),
    after: accessUnder(planned, resolvedPath),
    stagedAt,
    stagedBy: "Magus",
  }));
}

/** Combine the active rules with the draft into the rows of the list. */
function operatorPaths(codex: MockCodex): PathEntry[] {
  const changes = new Map(stagedPathChanges(codex).map((change) => [change.id, change]));

  // Active rules win here, so a staged change never hides the access in force.
  return Object.entries({ ...rulesAfter(codex), ...codex.rules })
    .map(([resolvedPath, { path, access, mountPath }]): PathEntry => {
      const change = changes.get(resolvedPath);
      const staged = codex.draft[resolvedPath]?.rule;
      return {
        name: nameOf(path),
        path,
        resolvedPath,
        mountPath: staged ? staged.mountPath : mountPath,
        owner: "operator",
        access,
        stagedAccess: codex.rules[resolvedPath] && staged?.access,
        status: change ? (staged ? "staged" : "removal-staged") : pathExists(resolvedPath) ? "active" : "missing",
        change,
        mountedIn: ["Vessel"],
        usedBy: ["Vessel service", "All jobs"],
        setting: access === "read-write" ? "work_sources" : "library_sources",
        loadedAt: LOADED_AT,
      };
    })
    .toSorted((a, b) => a.path.localeCompare(b.path));
}

export function createPathsApi({ mode, reactor, failingSaves }: Scenario): PathsApi {
  let savesToFail = failingSaves;

  const snapshot = (): PathsSnapshot => {
    const builtIn = lychdPaths.map((entry): PathEntry => {
      if (mode === "locked" || !entry.writeProtected) return entry;
      const warning = "Code running in Vessel can change its own settings.";
      return { ...entry, access: "read-write", warning, fixedReason: undefined };
    });
    return {
      home: HOME,
      entries: [...operatorPaths(readCodex()), ...builtIn],
      enforcement: { state: "unverified", layers: enforcementLayers, checkedAt: new Date().toISOString() },
    };
  };

  /** Write a rule to the draft, or to the active rules when the Codex is writable. */
  function save(resolvedPath: string, rule: ShareRequest | undefined): void {
    if (savesToFail > 0) {
      savesToFail -= 1;
      throw new Error("Vessel did not answer, so nothing was saved.");
    }
    const { rules, draft } = readCodex();
    const isActive = JSON.stringify(rules[resolvedPath]) === JSON.stringify(rule);
    delete draft[resolvedPath];
    if (mode === "locked") {
      // Going back to the active rule needs no change, so it only leaves the draft.
      if (!isActive) draft[resolvedPath] = { rule, stagedAt: new Date().toISOString() };
    } else if (rule) {
      rules[resolvedPath] = rule;
    } else {
      delete rules[resolvedPath];
    }
    writeCodex({ rules, draft });
  }

  return {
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
