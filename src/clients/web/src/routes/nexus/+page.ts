import { redirect } from "@sveltejs/kit";

/** Open Paths until the Nexus overview exists. */
export function load(): never {
  redirect(307, "/nexus/paths");
}
