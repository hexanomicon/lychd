"""The `lychd` subcommands and their arguments."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import httpx

from lychd.cli.base import api_url, not_running, post

# Heavy modules (the launcher, the parsers) are imported inside the commands that use them,
# so `lychd ask` and friends start quickly.


def cmd_setup(args: argparse.Namespace) -> int:
    from lychd.domain.orchestration import launcher

    return launcher.setup()


def cmd_start(args: argparse.Namespace) -> int:
    from lychd.domain.orchestration import launcher

    return launcher.start()


def cmd_stop(args: argparse.Namespace) -> int:
    from lychd.domain.orchestration import launcher

    return launcher.stop()


def cmd_status(args: argparse.Namespace) -> int:
    from lychd.domain.orchestration import housekeeping

    return housekeeping.status()


def cmd_uninstall(args: argparse.Namespace) -> int:
    from lychd.domain.orchestration import housekeeping

    return housekeeping.uninstall(yes=args.yes)


def cmd_ingest(args: argparse.Namespace) -> int:
    from lychd.domain.indexing.ingest import discover

    paths = [Path(x).expanduser().resolve() for x in args.paths]
    for path in paths:
        if not path.exists():
            raise SystemExit(f"Not found: {path}")

    if args.dump:  # show what the parser extracts; no server needed
        from lychd.domain.indexing.chunk import chunk_sections
        from lychd.domain.indexing.parse import parse

        for f in discover(paths):
            doc = parse(f)
            print(f"===== {f.name}: {len(chunk_sections(doc.sections))} chunks", end="")
            print(f", pages without text: {doc.skipped_pages}" if doc.skipped_pages else "")
            for s in doc.sections:
                print(f"--- {s.locator}\n{s.text}")
        return 0

    files = discover(paths)
    if not files:
        print("No PDF or Word (.docx) files found.")
        return 0
    print(f"Indexing {len(files)} file(s)…")
    res = post("/api/ingest", {"paths": [str(p) for p in paths]})
    if res is None:
        return not_running()
    failed = 0
    for f in res["files"]:
        if f["status"] == "error":
            failed += 1
            print(f"  [error]     {f['file_name']}: {f['error']}")
            continue
        line = f"  [{f['status']}] {f['file_name']}: {f['chunks']} chunks"
        if f["skipped_pages"]:
            pages = ", ".join(map(str, f["skipped_pages"]))
            line += f"; {len(f['skipped_pages'])} of {f['page_count']} pages had no text (images?): {pages}"
        print(line)
    if res.get("removed_missing"):
        print(f"  Forgot {res['removed_missing']} file(s) that no longer exist.")
    return 1 if failed else 0


def cmd_search(args: argparse.Namespace) -> int:
    res = post("/api/search", {"question": args.question, "top_k": args.k})
    if res is None:
        return not_running()
    if not res["sources"]:
        print("Nothing indexed yet. Add files with: lychd ingest <folder>")
    for s in res["sources"]:
        snippet = " ".join(s["text"].split())[:160]
        print(f"[{s['n']}] {s['file_name']}, {s['locator']}  (score {s['score']:.4f})\n    {snippet}")
    return 0


def cmd_ask(args: argparse.Namespace) -> int:
    sources: list[dict] = []
    cited: list[int] = []
    try:
        with httpx.stream("POST", api_url("/api/ask"), json={"question": args.question}, timeout=None) as r:
            if r.status_code >= 400:
                r.read()
                raise SystemExit(f"Error {r.status_code}: {r.text}")
            for line in r.iter_lines():
                if not line.strip():
                    continue
                event = json.loads(line)
                kind = event["type"]
                if kind == "sources":
                    sources = event["sources"]
                elif kind == "delta":
                    print(event["text"], end="", flush=True)
                elif kind == "done":
                    cited = event["cited"]
                elif kind == "error":
                    print(f"\nError: {event['message']}", file=sys.stderr)
                    return 1
    except httpx.ConnectError:
        return not_running()
    print()

    shown = sources if args.all else [s for s in sources if s["n"] in cited]
    if shown:
        print("\nSources:")
        for s in shown:
            print(f"  [{s['n']}] {s['file_name']}, {s['locator']}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="lychd",
        description="Ask questions about your local documents, answered by a local model.",
    )
    sub = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    sub.add_parser("setup", help="download the llama.cpp runtime, models and database image").set_defaults(
        func=cmd_setup
    )
    sub.add_parser("start", help="start everything (Ctrl-C stops it)").set_defaults(func=cmd_start)
    sub.add_parser("stop", help="stop LychD, or clean up after a crash").set_defaults(func=cmd_stop)
    sub.add_parser("status", help="show what's running and the disk space LychD uses").set_defaults(
        func=cmd_status
    )
    p = sub.add_parser("uninstall", help="delete everything LychD downloaded or created")
    p.add_argument("--yes", action="store_true", help="don't ask for confirmation")
    p.set_defaults(func=cmd_uninstall)

    p = sub.add_parser("ingest", help="index PDF and Word files (files or folders)")
    p.add_argument("paths", nargs="+")
    p.add_argument("--dump", action="store_true", help="only print the extracted text (no indexing)")
    p.set_defaults(func=cmd_ingest)

    p = sub.add_parser("search", help="show the passages that best match a question (no model answer)")
    p.add_argument("question")
    p.add_argument("-k", type=int, default=8, help="number of results (default 8)")
    p.set_defaults(func=cmd_search)

    p = sub.add_parser("ask", help="ask a question about your documents")
    p.add_argument("question")
    p.add_argument("--all", action="store_true", help="list all retrieved sources, not only cited ones")
    p.set_defaults(func=cmd_ask)
    return parser
