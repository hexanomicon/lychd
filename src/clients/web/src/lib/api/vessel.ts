/** Connects Altar to Vessel. */
import createClient from "openapi-fetch";
import type { AccessApi } from "./access.ts";
import type { AltarApi } from "./context.ts";
import type { paths } from "./openapi";
import type { OperatorToken } from "./token.svelte.ts";

/** Take the data of an answer, which a save leaves empty. A refusal rejects with Vessel's own explanation. */
function dataOf<T>({ data, error, response }: { data?: T; error?: unknown; response: Response }): T {
  if (response.ok) return data as T;
  const { detail } = (error || {}) as { detail?: string };
  throw new Error(detail ?? `Vessel answered with HTTP ${response.status}.`);
}

const notYet = (): Promise<never> => Promise.reject(new Error("Vessel cannot do this yet."));

export function createVesselApi(token: OperatorToken): AltarApi {
  const client = createClient<paths>({ baseUrl: window.location.origin, cache: "no-store", redirect: "error" });
  const authorization = (): string => `Bearer ${token.value}`;
  client.use({
    onRequest({ request }) {
      request.headers.set("Authorization", authorization());
      return request;
    },
    onResponse({ request, response }) {
      // A late answer to an old token must not clear the one that replaced it.
      if (response.status === 401 && request.headers.get("Authorization") === authorization()) token.refuse();
    },
  });

  return {
    // The token opens Nexus for whoever holds it.
    user: { id: "operator", name: "Operator", owner: false, access: { "view-nexus": "all", "edit-sandbox": "all" } },
    unavailable: ["Users", "Sigils"],
    codex: {
      async status() {
        return { ...dataOf(await client.GET("/nexus/codex")), staged: [], attention: [] };
      },
      discard: notYet,
    },
    paths: {
      async list() {
        return dataOf(await client.GET("/nexus/sandbox/paths"));
      },
      async browse(path, hidden) {
        const answer = await client.GET("/nexus/sandbox/paths/browse", { params: { query: { path, hidden } } });
        return answer.response.status === 404 ? undefined : dataOf(answer);
      },
      async share({ path, access }) {
        dataOf(await client.PUT("/nexus/sandbox/paths", { body: { path, access } }));
      },
      async stopSharing(path) {
        dataOf(await client.DELETE("/nexus/sandbox/paths", { params: { query: { path } } }));
      },
    },
    // Nexus never opens these views, so this only stands in for the type.
    access: new Proxy({} as AccessApi, { get: () => notYet }),
  };
}
