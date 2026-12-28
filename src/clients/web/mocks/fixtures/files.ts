/** The sample host filesystem. A folder is an object and a file is null. */
export interface Folder {
  [name: string]: Folder | null;
}

export const HOME = "/home/magus";

const homeFolder: Folder = {
  ".cache": { lychd: {} },
  ".config": { lychd: { "lychd.toml": null } },
  ".local": { share: { lychd: { core: {}, extensions: {}, lab: {}, postgres: { data: {} } } } },
  Documents: { Contracts: {}, Invoices: { "2026": {} }, Personal: {}, Receipts: {}, "budget.xlsx": null },
  Music: {},
  Projects: { notes: {}, site: { docs: {}, "package.json": null } },
  models: { "qwen3-14b-q4_k_m.gguf": null },
};

export const files: Folder = { etc: {}, home: { magus: homeFolder }, srv: {} };
