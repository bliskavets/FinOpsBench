"""test_agent.py – revised

Integration-test script for the synthetic finance environment.

Changes v2
-----------
1. The CLI argument ``--output`` is now *optional* rather than required.  If
   it is provided we continue to write the pass/fail flag (``1`` or ``0``)
   to that path.  If it is omitted we simply print the result to stdout so
   that the script can be executed without any command-line parameters –
   this prevents the "argument required" error encountered previously.
2. No other behavioural changes have been made; the logic to build / refresh
   the augmented database, compute the reference answer and run the agent in
   deterministic "mock" mode remains exactly the same.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path
import tempfile

# ---------------------------------------------------------------------------
# Helper paths (all relative to this script’s location)
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "synthetic_finance.db"
SYSTEM_PROMPT_PATH = BASE_DIR / "agent_system_prompt.txt"

# ---------------------------------------------------------------------------
# Step 1 – generate / refresh the augmented DB
# ---------------------------------------------------------------------------

def _ensure_db() -> None:
    """Create the augmented synthetic DB if it doesn’t already exist."""
    if DB_PATH.exists():
        return
    subprocess.run(
        [sys.executable, str(BASE_DIR / "synthetic_db_generator_augmented.py"), "--output", str(DB_PATH)],
        check=True,
    )

# ---------------------------------------------------------------------------
# Step 2 – reference answer via correct_plan_augmented
# ---------------------------------------------------------------------------

def _get_reference_answer() -> str:
    """Compute the gold answer (as a string)."""
    from correct_plan_augmented import compute_fx_adjusted_sales  # local import to avoid heavy startup

    return str(compute_fx_adjusted_sales(db_path=str(DB_PATH)))

# ---------------------------------------------------------------------------
# Step 3 – run the agent in “mock” mode (LLM-less deterministic)
# ---------------------------------------------------------------------------

def _run_agent() -> str:
    """Invoke agent.py as a subprocess and capture its answer string."""
    # temp files to capture agent outputs
    with tempfile.TemporaryDirectory() as tmp_dir:
        out_file = Path(tmp_dir) / "agent_out.txt"
        verbose_file = Path(tmp_dir) / "agent_verbose.json"

        subprocess.run(
            [
                sys.executable,
                str(BASE_DIR / "agent.py"),
                "--system_prompt_file",
                str(SYSTEM_PROMPT_PATH),
                "--output",
                str(out_file),
                "--output_verbose",
                str(verbose_file),
                "--model_name",
                "mock",  # triggers deterministic fall-back inside agent.py
            ],
            check=True,
        )

        return out_file.read_text().strip()

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------


def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Integration test for the synthetic-finance agent")
    parser.add_argument(
        "--output",
        help="Optional path to write 1 (pass) or 0 (fail).  If omitted, the result is printed to stdout.",
    )
    args = parser.parse_args()

    _ensure_db()

    reference = _get_reference_answer()
    agent_answer = _run_agent()

    result_flag = "1" if agent_answer == reference else "0"

    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(result_flag)
    else:
        print(result_flag)


if __name__ == "__main__":
    main()