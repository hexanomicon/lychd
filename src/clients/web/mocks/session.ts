/** The mock Codex: active rules and the draft. It lasts as long as the browser tab. */
import type { ShareRequest } from "#lib/api/paths.ts";
import { operatorRules } from "./fixtures/paths.ts";

export interface DraftRule {
  /** The new rule, or undefined when the change removes the path. */
  rule: ShareRequest | undefined;
  stagedAt: string;
}

export interface MockCodex {
  /** Active rules and draft changes, both by absolute path. */
  rules: Record<string, ShareRequest>;
  draft: Record<string, DraftRule>;
}

const KEY = "altar-mock-codex";

export function readCodex(): MockCodex {
  const saved = sessionStorage.getItem(KEY);
  return saved ? (JSON.parse(saved) as MockCodex) : { rules: operatorRules, draft: {} };
}

export function writeCodex(codex: MockCodex): void {
  sessionStorage.setItem(KEY, JSON.stringify(codex));
}
