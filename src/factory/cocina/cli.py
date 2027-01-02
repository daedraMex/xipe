"""``xipe <machine>``: the entry point each Cocina job runs."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .cocinar import cook, opencode_agent
from .entregar import deliver
from .gate import should_cook
from .revisar import opencode_reviewer
from .shell import run
from .verificar import verify


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="xipe")
    sub = parser.add_subparsers(dest="machine", required=True)

    gate = sub.add_parser("gate")
    gate.add_argument("--event", type=Path, required=True)
    gate.add_argument("--owner", required=True)

    cocinar = sub.add_parser("cocinar")
    cocinar.add_argument("--repo", type=Path, required=True)
    cocinar.add_argument("--issue", type=Path, required=True)
    cocinar.add_argument("--out", type=Path, required=True)
    cocinar.add_argument("--base-sha", required=True)

    verificar = sub.add_parser("verificar")
    verificar.add_argument("--repo", type=Path, required=True)
    verificar.add_argument("--artifact", type=Path, required=True)
    verificar.add_argument("--out", type=Path, required=True)

    entregar = sub.add_parser("entregar")
    entregar.add_argument("--repo", type=Path, required=True)
    entregar.add_argument("--artifact", type=Path, required=True)
    entregar.add_argument("--verdict", type=Path, required=True)
    entregar.add_argument("--bot-name", required=True)
    entregar.add_argument("--bot-id", required=True)

    args = parser.parse_args(argv)
    if args.machine == "gate":
        ok, message = should_cook(json.loads(args.event.read_text(encoding="utf-8")), args.owner)
        _output("cook", "true" if ok else "false")
        _output("message", message.replace("\n", " "))
        return 0
    if args.machine == "cocinar":
        issue = json.loads(args.issue.read_text(encoding="utf-8"))
        result = cook(
            args.repo.resolve(),
            issue,
            args.out.resolve(),
            base_sha=args.base_sha,
            runner=run,
            agent=opencode_agent(run),
            reviewer=opencode_reviewer(run),
        )
        print(
            f"cocinar: {result.status} after {result.attempts} attempt(s), "
            f"{len(result.rounds)} Ronda(s)"
        )
        return 0
    if args.machine == "verificar":
        repo, art, out = args.repo.resolve(), args.artifact.resolve(), args.out.resolve()
        verdict = verify(repo, art, out, runner=run)
        print(f"verificar: deliver={verdict.deliver} ({verdict.reason})")
        return 0
    outcome = deliver(
        args.repo.resolve(),
        args.artifact.resolve(),
        args.verdict.resolve(),
        bot_name=args.bot_name,
        bot_id=args.bot_id,
        runner=run,
    )
    print(f"entregar: {outcome}")
    return 0


def _output(name: str, value: str) -> None:
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(f"{name}={value}\n")
    else:
        print(f"{name}={value}")


if __name__ == "__main__":
    sys.exit(main())
