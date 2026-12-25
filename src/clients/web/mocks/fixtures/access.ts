/** Sample people and Sigils, matching the Access mockups. Dates are relative to today, so nothing expires by itself. */
import type {
  Access,
  AccessEnd,
  AccessEvent,
  Device,
  Holding,
  Permission,
  Reach,
  Run,
  SigilText,
} from "#lib/api/access.ts";
import { isoDay } from "#lib/format.ts";
import type { AccessData } from "../access-state.ts";

/** A user as the Codex keeps it. */
export interface UserRune extends Holding {
  name: string;
  note?: string;
}

/** A Sigil as the Codex keeps it. */
export interface SigilRune extends SigilText {
  custom: boolean;
  access: Access;
}

/** What Vessel keeps about a user outside the Codex. */
export interface Session {
  lastSeen?: string;
  linkExpiresAt?: string;
  ended?: AccessEnd;
  devices: Device[];
  history: AccessEvent[];
}

/** Work of a user, and the permission it stops without. */
export interface SampleRun extends Run {
  user: string;
  needs: Permission;
}

const HOUR = 3_600_000;
const hoursAgo = (hours: number): string => new Date(Date.now() - hours * HOUR).toISOString();
const daysAgo = (days: number): string => hoursAgo(days * 24);

const memberAccess: Access = {
  "use-bridge": "all",
  "view-projects": "all",
  "view-workflows": "all",
  "run-workflows": "all",
  "use-applications": "all",
};

export const sampleSigils = {
  operator: {
    name: "Operator",
    summary: "Runs Nexus: sandbox, Animators, switching",
    custom: false,
    access: {
      ...memberAccess,
      "approve-steps": "all",
      "view-all-runs": "all",
      "view-nexus": "all",
      "edit-sandbox": "all",
      "edit-animators": "all",
      "switch-soulstones": "all",
    },
  },
  member: { name: "Member", summary: "Bridge, workflows and applications", custom: false, access: memberAccess },
  viewer: {
    name: "Viewer",
    summary: "Views everything, changes nothing",
    custom: false,
    access: { "view-projects": "all", "view-workflows": "all", "view-all-runs": "all", "view-nexus": "all" },
  },
  "docs-editor": {
    name: "Docs editor",
    summary: "Member, plus edit the Update docs workflow",
    custom: true,
    access: { ...memberAccess, "edit-workflows": ["Update docs"] },
  },
  "access-manager": {
    name: "Access manager",
    summary: "Adds people and gives Sigils",
    custom: true,
    access: { "view-nexus": "all", "manage-access": "all" },
  },
} satisfies Record<string, SigilRune>;

export const sampleUsers = {
  magus: { name: "Magus", owner: true, grants: [] },
  ada: {
    name: "Ada",
    owner: false,
    grants: [
      { sigil: "operator", since: daysAgo(23), givenBy: "Magus" },
      { sigil: "access-manager", since: daysAgo(9), givenBy: "Magus" },
    ],
  },
  lin: { name: "Lin", owner: false, grants: [{ sigil: "viewer", since: daysAgo(16), givenBy: "Magus" }] },
  noor: {
    name: "Noor",
    note: "Design",
    owner: false,
    grants: [
      { sigil: "member", since: daysAgo(12), givenBy: "Ada", until: isoDay(new Date(Date.now() + 10 * 24 * HOUR)) },
    ],
  },
  ivo: {
    name: "Ivo",
    note: "Documentation",
    owner: false,
    grants: [
      { sigil: "member", since: daysAgo(1), givenBy: "Magus" },
      { sigil: "docs-editor", since: daysAgo(1), givenBy: "Magus" },
    ],
  },
} satisfies Record<string, UserRune>;

const sampleSessions = {
  magus: {
    lastSeen: hoursAgo(0),
    devices: [
      {
        id: "magus-1",
        name: "Safari · macOS",
        kind: "computer",
        via: "This computer",
        lastSeen: hoursAgo(0),
      },
      {
        id: "magus-2",
        name: "Firefox · Ubuntu",
        kind: "computer",
        via: "Tether peer magus-laptop",
        lastSeen: daysAgo(2),
      },
    ],
    history: [],
  },
  ada: {
    lastSeen: hoursAgo(1),
    devices: [
      { id: "ada-1", name: "Firefox · macOS", kind: "computer", via: "This computer", lastSeen: hoursAgo(1) },
      { id: "ada-2", name: "Chrome · Android", kind: "phone", via: "Tether peer ada-phone", lastSeen: daysAgo(1) },
    ],
    history: [
      { at: daysAgo(9), text: "Access manager given", by: "Magus" },
      { at: daysAgo(23), text: "Operator given", by: "Magus" },
    ],
  },
  lin: {
    lastSeen: daysAgo(1),
    devices: [
      {
        id: "lin-1",
        name: "Edge · Windows",
        kind: "computer",
        via: "Tether peer lin-desk",
        lastSeen: daysAgo(1),
      },
    ],
    history: [{ at: daysAgo(16), text: "Viewer given", by: "Magus" }],
  },
  noor: {
    lastSeen: hoursAgo(0.5),
    devices: [
      { id: "noor-1", name: "Safari · macOS", kind: "computer", via: "Tether peer noor-mac", lastSeen: hoursAgo(0.5) },
      { id: "noor-2", name: "Safari · iOS", kind: "phone", via: "Tether peer noor-phone", lastSeen: daysAgo(3) },
    ],
    history: [{ at: daysAgo(12), text: "Member given", by: "Ada" }],
  },
  ivo: {
    linkExpiresAt: hoursAgo(-20),
    devices: [],
    history: [{ at: daysAgo(1), text: "Member and Docs editor given", by: "Magus" }],
  },
} satisfies Record<string, Session>;

const sampleRuns: SampleRun[] = [
  { user: "noor", name: "Weekly digest", state: "running", needs: "run-workflows" },
  { user: "noor", name: "Draft reply", state: "queued", needs: "use-bridge" },
  { user: "noor", name: "Expense check", state: "waiting", needs: "run-workflows" },
];

/** Workflows that need more than permission to run them. */
export const workflowNeeds: Record<string, Permission> = { "Release review": "approve-steps" };

/** What a permission can name. */
export const sampleItems = {
  projects: ["Household", "LychD", "Website"],
  workflows: ["Expense check", "Release review", "Update docs", "Weekly digest"],
};

export const sampleReach: Reach[] = [
  { name: "This computer", open: true },
  { name: "Tether peers", open: true, peers: ["magus-laptop"] },
  { name: "Local network", open: false },
];

const usual: AccessData = {
  users: { active: sampleUsers, pending: {} },
  sigils: { active: sampleSigils, pending: {} },
  removals: {},
  sessions: sampleSessions,
  runs: sampleRuns,
};

const { magus } = sampleUsers;
const { operator, member, viewer } = sampleSigils;
const refused = { codex: "out-of-date", at: hoursAgo(26), by: "Magus" } as const;

/** The states that Access can start in. */
export const sampleAccess: Record<"usual" | "solo" | "refused", AccessData> = {
  usual,
  /** A new instance, which only its owner uses. */
  solo: {
    users: { active: { magus }, pending: {} },
    sigils: { active: { operator, member, viewer }, pending: {} },
    removals: {},
    sessions: { magus: sampleSessions.magus },
    runs: [],
  },
  /** The host refused the draft, and a sign-in link expired. */
  refused: {
    ...usual,
    users: {
      active: sampleUsers,
      pending: { ravi: { ...refused, value: { name: "Ravi", owner: false, grants: [{ sigil: "member" }] } } },
    },
    removals: { noor: refused },
    sessions: {
      ...sampleSessions,
      ivo: { ...sampleSessions.ivo, linkExpiresAt: hoursAgo(2) },
      noor: {
        history: sampleSessions.noor.history,
        lastSeen: hoursAgo(27),
        devices: [],
        ended: { at: refused.at, by: "Magus", devices: 2, runs: [] },
      },
    },
    runs: [],
  },
};
