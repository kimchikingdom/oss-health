#!/usr/bin/env python3
"""oss-health: A zero-dependency CLI tool to audit Open Source repository readiness.

Built for MLH Global Hack Week: Open Source Week.
Checks local directories or public GitHub repositories for essential open-source
files (README, LICENSE, CONTRIBUTING, CODE_OF_CONDUCT, .gitignore, CI workflows)
and prints an actionable readiness score.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable


@dataclass
class CheckResult:
    name: str
    passed: bool
    weight: int
    details: str
    recommendation: str


CHECKS = [
    (
        "README",
        25,
        ("readme.md", "readme.rst", "readme.txt", "readme"),
        "Add a README.md explaining what the project does, how to install it, and usage examples.",
    ),
    (
        "LICENSE",
        25,
        ("license", "license.md", "license.txt", "copying", "copying.md"),
        "Add an open-source LICENSE file (e.g., MIT or Apache-2.0) so others can legally use and contribute.",
    ),
    (
        ".gitignore",
        15,
        (".gitignore",),
        "Add a .gitignore file to prevent temporary files, caches, and secrets from being committed.",
    ),
    (
        "CONTRIBUTING",
        15,
        ("contributing.md", ".github/contributing.md", "docs/contributing.md"),
        "Add a CONTRIBUTING.md guide explaining how to open issues, run tests, and submit pull requests.",
    ),
    (
        "CODE_OF_CONDUCT",
        10,
        ("code_of_conduct.md", ".github/code_of_conduct.md", "docs/code_of_conduct.md"),
        "Add a CODE_OF_CONDUCT.md to establish welcoming community standards.",
    ),
    (
        "CI / Workflows",
        10,
        (".github/workflows", ".gitlab-ci.yml", ".circleci/config.yml"),
        "Set up automated CI workflows (e.g., GitHub Actions under .github/workflows/) to run tests on PRs.",
    ),
]


def collect_local_entries(root: Path) -> set[str]:
    entries: set[str] = set()
    if not root.exists():
        raise FileNotFoundError(f"Path not found: {root}")
    for item in root.iterdir():
        entries.add(item.name.lower())
    github_dir = root / ".github"
    if github_dir.is_dir():
        for item in github_dir.iterdir():
            entries.add(f".github/{item.name.lower()}")
    docs_dir = root / "docs"
    if docs_dir.is_dir():
        for item in docs_dir.iterdir():
            entries.add(f"docs/{item.name.lower()}")
    circleci_dir = root / ".circleci"
    if circleci_dir.is_dir():
        for item in circleci_dir.iterdir():
            entries.add(f".circleci/{item.name.lower()}")
    return entries


def collect_github_entries(repo: str) -> set[str]:
    repo = repo.strip().strip("/")
    if repo.count("/") != 1:
        raise ValueError("GitHub repository must be in 'owner/repo' format.")

    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "oss-health-cli/1.0",
    }

    def fetch_dir(subpath: str = "") -> list[str]:
        url = f"https://api.github.com/repos/{repo}/contents/{subpath}".rstrip("/")
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                return []
            raise RuntimeError(f"GitHub API error ({exc.code}) for {url}") from exc
        if not isinstance(data, list):
            return []
        prefix = f"{subpath}/" if subpath else ""
        return [f"{prefix}{item['name']}".lower() for item in data if "name" in item]

    root_items = fetch_dir("")
    if not root_items:
        raise RuntimeError(f"Repository '{repo}' not found or is empty/private.")

    entries = set(root_items)
    if ".github" in entries:
        entries.update(fetch_dir(".github"))
    if "docs" in entries:
        entries.update(fetch_dir("docs"))
    if ".circleci" in entries:
        entries.update(fetch_dir(".circleci"))
    return entries


def evaluate_entries(entries: Iterable[str]) -> list[CheckResult]:
    entry_set = {e.lower() for e in entries}
    results: list[CheckResult] = []
    for name, weight, candidates, recommendation in CHECKS:
        matched = next((c for c in candidates if c in entry_set), None)
        passed = matched is not None
        details = f"Found: {matched}" if passed else "Missing"
        results.append(
            CheckResult(
                name=name,
                passed=passed,
                weight=weight,
                details=details,
                recommendation=recommendation,
            )
        )
    return results


def grade_from_score(score: int) -> str:
    if score >= 90:
        return "A (Open-Source Ready)"
    if score >= 75:
        return "B (Good, minor polish needed)"
    if score >= 50:
        return "C (Basic, missing community files)"
    return "D (Needs essential open-source setup)"


def render_text_report(target: str, results: list[CheckResult]) -> str:
    total = sum(r.weight for r in results)
    earned = sum(r.weight for r in results if r.passed)
    pct = round((earned / total) * 100) if total else 0
    lines = [
        f"OSS Health Report for: {target}",
        "=" * 52,
    ]
    for r in results:
        mark = "[PASS]" if r.passed else "[FAIL]"
        lines.append(f"  {mark} {r.name:<18} ({r.weight:>2} pts)  {r.details}")
    lines.append("-" * 52)
    lines.append(f"Score: {earned}/{total} ({pct}%)  |  Grade: {grade_from_score(pct)}")

    missing = [r for r in results if not r.passed]
    if missing:
        lines.append("\nRecommended Next Steps:")
        for idx, r in enumerate(missing, 1):
            lines.append(f"  {idx}. {r.name}: {r.recommendation}")
    else:
        lines.append("\nAll open-source readiness checks passed!")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="oss-health",
        description="Audit a local folder or public GitHub repo for open-source readiness.",
    )
    target_group = parser.add_mutually_exclusive_group()
    target_group.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Path to a local project directory (default: current directory).",
    )
    target_group.add_argument(
        "--github",
        metavar="OWNER/REPO",
        help="Audit a public GitHub repository (e.g., python/cpython).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output results as structured JSON.",
    )
    parser.add_argument(
        "--min-score",
        type=int,
        default=0,
        help="Exit with code 1 if the score is below this threshold (useful in CI).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.github:
            target = f"github:{args.github}"
            entries = collect_github_entries(args.github)
        else:
            root = Path(args.path).resolve()
            target = str(root)
            entries = collect_local_entries(root)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    results = evaluate_entries(entries)
    total = sum(r.weight for r in results)
    earned = sum(r.weight for r in results if r.passed)
    pct = round((earned / total) * 100) if total else 0

    if args.json:
        payload = {
            "target": target,
            "score": earned,
            "max_score": total,
            "percent": pct,
            "grade": grade_from_score(pct),
            "checks": [asdict(r) for r in results],
        }
        print(json.dumps(payload, indent=2))
    else:
        print(render_text_report(target, results))

    return 1 if pct < args.min_score else 0


if __name__ == "__main__":
    raise SystemExit(main())
