/** How a row says that its change has not fully reached the Codex. */
import type { CodexState } from "#lib/api/codex.ts";
import type { ChipTone } from "#lib/components/controls/chip.ts";

export interface StatusLabel {
  text: string;
  tone: ChipTone;
  /** What the status means for the entry, in one sentence. */
  meaning?: string;
}

export const codexStateLabels: Record<CodexState, StatusLabel> = {
  staged: { text: "Staged", tone: "violet", meaning: "This change waits in the draft until the host applies it." },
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
};
