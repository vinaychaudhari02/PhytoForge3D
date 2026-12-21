"""Command-line interface for agents and human users."""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from .agent import solve
from .export import export
from .references import apply, load_review
from .spec import read


def main(argv=None):
    cli = argparse.ArgumentParser(prog="plantbuilder")
    cli.add_argument("action", choices=["inspect", "build"])
    cli.add_argument("profile", type=Path)
    cli.add_argument("--out", type=Path)
    cli.add_argument("--review", type=Path)
    cli.add_argument("--seed", type=int, default=42)
    cli.add_argument("--rounds", type=int, choices=range(4), default=3)
    cli.add_argument("--blend", action="store_true")
    cli.add_argument("--render", action="store_true")
    args = cli.parse_args(argv)
    if args.action == "build" and not args.out:
        cli.error("build needs --out")
    try:
        original = read(args.profile)
        review = load_review(args.review) if args.review else None
        design = apply(original, review) if args.review else original
        poses, report = solve(design, args.seed, args.rounds)
        if review:
            report.update(reference_review=review, original=original)
        payload = json.dumps(report, indent=2, allow_nan=False)
        if args.action == "inspect":
            print(payload)
        else:
            args.out.mkdir(parents=True, exist_ok=False)
            (args.out / "report.json").write_text(payload + "\n")
            if report["status"] == "passed":
                export(poses, args.out, args.blend, args.render, os.getenv("BLENDER"))
            print(report["status"], args.out / "report.json")
        return 0 if report["status"] == "passed" else 2
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
