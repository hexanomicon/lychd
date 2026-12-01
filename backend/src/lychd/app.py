"""LychD v1 backend."""

from litestar import Litestar, get

HOST = "127.0.0.1"  # local only: never reachable from other machines
PORT = 7700


@get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


app = Litestar(route_handlers=[health])


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=HOST, port=PORT)
