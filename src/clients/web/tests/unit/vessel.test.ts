/** What Altar sends to Vessel, and how it reads the answers. */
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { OperatorToken } from "#lib/api/token.svelte.ts";
import { createVesselApi } from "#lib/api/vessel.ts";

const fetchMock = vi.fn<(request: Request) => Promise<Response>>();

beforeEach(() => vi.stubGlobal("fetch", fetchMock));
afterEach(() => {
  vi.unstubAllGlobals();
  fetchMock.mockReset();
});

const answer = (status: number, body: unknown): Response => Response.json(body, { status });

function connect() {
  const token = new OperatorToken();
  token.use("secret");
  return { token, api: createVesselApi(token) };
}

it("sends the token and adds an empty draft to the Codex status", async () => {
  const { api } = connect();
  fetchMock.mockResolvedValue(answer(200, { mode: "locked", reactor: "not-used" }));

  expect(await api.codex.status()).toEqual({ mode: "locked", reactor: "not-used", staged: [], attention: [] });

  const [request] = fetchMock.mock.calls[0]!;
  expect(new URL(request.url).pathname).toBe("/nexus/codex");
  expect(request.headers.get("Authorization")).toBe("Bearer secret");
});

it("tells a missing folder from one that Vessel refuses to list", async () => {
  const { api } = connect();

  fetchMock.mockResolvedValueOnce(answer(404, { detail: "Not Found" }));
  expect(await api.paths.browse("/gone/", false)).toBeUndefined();

  fetchMock.mockResolvedValueOnce(answer(403, { detail: "Vessel may not read this folder." }));
  await expect(api.paths.browse("/private/", false)).rejects.toThrow("Vessel may not read this folder.");
});

it("explains an answer that does not come from Vessel", async () => {
  const { api } = connect();
  fetchMock.mockResolvedValue(new Response("", { status: 502 }));

  await expect(api.paths.list()).rejects.toThrow("Vessel answered with HTTP 502.");
});

it("forgets a refused token, but not the one that replaced it", async () => {
  const { api, token } = connect();
  let answerLate = (_: Response): void => undefined;
  fetchMock.mockReturnValueOnce(new Promise((resolve) => (answerLate = resolve)));
  fetchMock.mockResolvedValueOnce(answer(401, { detail: "Unauthorized" }));
  const late = api.codex.status();

  await expect(api.paths.list()).rejects.toThrow();
  expect(token).toMatchObject({ value: "", refused: true });
  expect(new OperatorToken().value).toBe("");

  token.use("better");
  answerLate(answer(401, { detail: "Unauthorized" }));
  await expect(late).rejects.toThrow();
  expect(token).toMatchObject({ value: "better", refused: false });
});
