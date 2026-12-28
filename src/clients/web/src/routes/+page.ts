import { redirect } from "@sveltejs/kit";

/** Open Nexus first, because it is the only section that exists so far. */
export function load(): never {
  redirect(307, "/nexus");
}
