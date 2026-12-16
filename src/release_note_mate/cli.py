"""Command line interface for ReleaseNote Mate."""

from __future__ import annotations

import argparse
import math
import os
import re
import sys
import tempfile
from pathlib import Path

from typing import Any

from . import __version__
from .github import GitHubClient, GitHubError
from .notes import filter_pull_requests, render_release_notes


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="release-note-mate",
        description="Generate a Markdown draft from PRs merged between two Git refs.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("repository", help="GitHub repository in OWNER/REPO form")
    parser.add_argument("base", help="Starting Git ref, such as v1.2.0")
    parser.add_argument("head", help="Ending Git ref, such as v1.3.0")
    parser.add_argument("-o", "--output", help="Output file (default: stdout)")
    parser.add_argument(
        "--include-label", action="append", default=[], metavar="LABEL",
        help="Keep only PRs carrying this label; repeat to match multiple labels",
    )
    parser.add_argument(
        "--exclude-label", action="append", default=[], metavar="LABEL",
        help="Exclude PRs carrying this label; repeat as needed",
    )
    parser.add_argument("--token", help="GitHub token (or set GITHUB_TOKEN)")
    parser.add_argument(
        "--timeout", type=float, default=20.0, metavar="SECONDS",
        help="Timeout for each GitHub API request (default: 20)",
    )
    return parser


def collect_pull_requests(
    repository: str, base: str, head: str, client: GitHubClient
) -> list[dict[str, Any]]:
    comparison = client.compare(repository, base, head)
    commit_shas = set()
    for commit in comparison["commits"]:
        sha = commit.get("sha")
        if not isinstance(sha, str) or not sha:
            raise GitHubError("GitHub returned a commit without a valid SHA")
        commit_shas.add(sha)
    pulls_by_number = {}
    for sha in sorted(commit_shas):
        for pull in client.associated_pull_requests(repository, sha):
            number = pull.get("number")
            pull_base = pull.get("base")
            base_repo = pull_base.get("repo") if isinstance(pull_base, dict) else None
            base_name = base_repo.get("full_name") if isinstance(base_repo, dict) else None
            merge_sha = pull.get("merge_commit_sha")
            if (
                pull.get("merged_at")
                and isinstance(merge_sha, str) and merge_sha in commit_shas
                and isinstance(base_name, str)
                and base_name.casefold() == repository.casefold()
                and type(number) is int
                and number > 0
            ):
                pulls_by_number[number] = pull
    return [pulls_by_number[number] for number in sorted(pulls_by_number)]


def generate(repository: str, base: str, head: str, client: GitHubClient) -> str:
    pulls = collect_pull_requests(repository, base, head, client)
    return render_release_notes(repository, base, head, pulls)


def _write_output(path: str, content: str) -> None:
    destination = Path(path)
    temporary_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=destination.parent,
            prefix=f".{destination.name}.",
            suffix=".tmp",
            delete=False,
        ) as output_file:
            temporary_path = output_file.name
            output_file.write(content)
            output_file.flush()
            os.fsync(output_file.fileno())
        os.replace(temporary_path, destination)
    except OSError:
        if temporary_path is not None:
            try:
                os.unlink(temporary_path)
            except OSError:
                pass
        raise


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", args.repository) or any(
        part in {".", ".."} for part in args.repository.split("/")
    ):
        parser.error("repository must be a valid OWNER/REPO name")
    if (
        not args.base.strip() or not args.head.strip()
        or any(ord(char) < 32 or ord(char) == 127 for char in args.base + args.head)
    ):
        parser.error("base and head refs must be nonempty and contain no control characters")
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("--timeout must be a finite number greater than zero")

    try:
        pulls = collect_pull_requests(
            args.repository,
            args.base,
            args.head,
            GitHubClient(token=args.token, timeout=args.timeout),
        )
        pulls = filter_pull_requests(pulls, args.include_label, args.exclude_label)
        notes = render_release_notes(args.repository, args.base, args.head, pulls)
    except GitHubError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.output:
        try:
            _write_output(args.output, notes)
        except OSError as exc:
            print(f"Error writing {args.output}: {exc}", file=sys.stderr)
            return 1
    else:
        sys.stdout.write(notes)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
