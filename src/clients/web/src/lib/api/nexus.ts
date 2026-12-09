import createClient from "openapi-fetch";
import type { paths } from "./openapi";

/** Read an approved UTF-8 file from the Vessel serving Altar. */
export async function readNexusFile(path: string, token: string): Promise<string> {
  const client = createClient<paths>({ baseUrl: window.location.origin });
  const { data, response } = await client.GET("/nexus/files", {
    params: { query: { path } },
    headers: { Authorization: `Bearer ${token}` },
    cache: "no-store",
    redirect: "error",
  });
  if (!data) {
    throw new Error(`Nexus file preview failed (HTTP ${response.status}).`);
  }
  return data.text;
}
