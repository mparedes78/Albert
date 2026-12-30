"""Verify the Core foundation layout and optionally the 007-J logging contract."""
import argparse
import ast
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
INTENT = ROOT / "experiments" / "EXP-001" / "intent-execution"


def check_layout():
    required = (
        ROOT / "README.md",
        ROOT / "docs/core/BASELINE.md",
        ROOT / "docs/core/EXECUTION_PLAN.md",
        ROOT / "docs/core/ARCHITECTURE_PROPOSAL.md",
        ROOT / "src/albert/README.md",
        ROOT / "tests/README.md",
        INTENT / "README-007J-original.md",
        INTENT / "EXP-001_007HI_Conversational_Review.md",
        INTENT / "AlbertIQ_Intent_007J.py",
        INTENT / "test_007j.py",
        INTENT / "test_007j_authorization_log.py",
    )
    missing = [str(p.relative_to(ROOT)) for p in required if not p.is_file()]
    misplaced = [p.name for p in ROOT.glob("AlbertIQ_Intent_*.py")]
    misplaced.extend(p.name for p in ROOT.glob("AlbertIQ_STT_*.py"))
    if (ROOT / "test_007j.py").exists():
        misplaced.append("test_007j.py")
    if missing or misplaced:
        raise SystemExit(f"Layout check failed: missing={missing}; misplaced={misplaced}")
    sources = sorted(INTENT.glob("*.py"))
    for path in sources:
        ast.parse(path.read_bytes(), filename=str(path))
    print(f"Layout PASS; syntax checked for {len(sources)} experimental Python files.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--authorization-log", action="store_true",
                        help="Run only the simulated authorization logging regression.")
    args = parser.parse_args()
    check_layout()
    if args.authorization_log:
        status = subprocess.run(
            [sys.executable, "-B", str(INTENT / "test_007j_authorization_log.py")],
            cwd=INTENT,
            check=False,
        ).returncode
        return status
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
