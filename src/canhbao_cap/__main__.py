"""Command line: canhbao-cap bulletin.txt --sender you@example.org"""

from __future__ import annotations

import argparse
import json
import sys

from . import BulletinError, __version__, parse, to_cap


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="canhbao-cap", description=__doc__)
    ap.add_argument("file", help="text of one bulletin in UTF-8, or - for standard input")
    ap.add_argument("--format", choices=("cap", "json"), default="cap")
    ap.add_argument("--sender", help="who publishes the CAP message (needed for --format cap)")
    ap.add_argument("--status", default="Draft", help="CAP status, default Draft")
    ap.add_argument("--web", help="address of the original bulletin")
    ap.add_argument("--version", action="version", version=__version__)
    args = ap.parse_args(argv)
    if args.format == "cap" and not args.sender:
        ap.error("--sender is needed for --format cap")
    if args.file == "-":
        text = sys.stdin.buffer.read().decode("utf-8")
    else:
        with open(args.file, encoding="utf-8") as f:
            text = f.read()
    try:
        bulletin = parse(text)
        if args.format == "json":
            out = json.dumps(bulletin.to_dict(), ensure_ascii=False, indent=2) + "\n"
        else:
            out = to_cap(bulletin, sender=args.sender, status=args.status, web=args.web)
    except BulletinError as e:
        for p in e.problems:
            print(f"refused [{p.code}] {p}", file=sys.stderr)
        return 2
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    for w in bulletin.warnings:
        print(f"warning: {w}", file=sys.stderr)
    sys.stdout.buffer.write(out.encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
