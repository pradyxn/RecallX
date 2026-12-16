"""Run local quality checks for Pradyun-owned files."""

from __future__ import annotations
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(label: str, command: list[str]) -> bool:
    print(f"\n== {label} ==", flush=True)
    result = subprocess.run(command, cwd=ROOT)
    print(f"[{ 'PASS' if result.returncode == 0 else 'FAIL' }] {label}", flush=True)
    return result.returncode == 0


def main() -> int:
    checks = [
        ("Python syntax", [sys.executable, "-m", "compileall", "-q", "frontend", "backend/app/security", "scripts"]),
        ("Frontend and security tests", [sys.executable, "-m", "pytest", "-q", "tests/frontend", "tests/security"]),
        ("Git whitespace check (feature branch vs main)", ["git", "diff", "--check", "main...HEAD"]),
        ("Git whitespace check (working tree)", ["git", "diff", "--check"]),
    ]
    results = [run(label, command) for label, command in checks]
    print(f"\n{sum(results)}/{len(results)} checks passed.")
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
