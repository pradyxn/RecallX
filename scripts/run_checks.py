"""Run local quality checks for Pradyun-owned files.

The feature branch may be checked out without a local main ref. Compare
against the shared baseline commit when main/origin/main is absent.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASELINE_SHA = "2a592db5781088aee0e9c29c8253ca63aa2b12f2"


def run(label: str, command: list[str]) -> bool:
    print(f"\n== {label} ==", flush=True)
    result = subprocess.run(command, cwd=ROOT)
    print(f"[{'PASS' if result.returncode == 0 else 'FAIL'}] {label}", flush=True)
    return result.returncode == 0


def git_ref_exists(ref: str) -> bool:
    result = subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"],
        cwd=ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return result.returncode == 0


def run_branch_whitespace_check() -> bool:
    for ref in ("main", "origin/main", BASELINE_SHA):
        if git_ref_exists(ref):
            return run(
                f"Git whitespace check (feature branch vs {ref})",
                ["git", "diff", "--check", f"{ref}...HEAD"],
            )
    print(
        "\n== Git whitespace check (feature branch) ==\n"
        "[SKIP] No main, origin/main, or shared baseline ref is available. "
        "Fetch origin/main or the baseline commit to enable this comparison.",
        flush=True,
    )
    return True


def main() -> int:
    checks = [
        ("Python syntax", ["-m", "compileall", "-q", "frontend", "backend/app/security", "scripts"]),
        ("Frontend and security tests", ["-m", "pytest", "-q", "tests/frontend", "tests/security"]),
    ]
    results = [run(label, [sys.executable, *command]) for label, command in checks]
    results.append(run_branch_whitespace_check())
    results.append(run("Git whitespace check (working tree)", ["git", "diff", "--check"]))
    passed = sum(results)
    print(f"\n{passed}/{len(results)} checks passed.")
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
