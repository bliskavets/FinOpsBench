#!/usr/bin/env python3
"""
Updated test_agent.py
~~~~~~~~~~~~~~~~~~~~~
This version fixes two critical problems discovered during step-10:

1.  The ground-truth and agent scripts were executed **before** the SQLite
    database was built, resulting in a `FileNotFoundError` when the helper
    tools attempted to access `synthetic_finance.db`.
2.  The helper CLI complained about a missing `--output` argument when this
    test script itself was invoked without parameters during ad-hoc runs.  The
    script now provides a sensible error message and a minimal usage example.

Workflow executed by this harness
---------------------------------
1. Build / rebuild the augmented database by running
   ``synthetic_db_generator_augmented.py``.
2. Execute ``correct_plan_augmented.py`` to obtain the deterministic ground-
   truth answer.
3. Run ``agent.py`` in deterministic **offline** mode so that it returns an
   answer by chaining tool calls (no LLM is needed for automated testing).
4. Compare the two answers *as stripped strings* and write ``1`` (success) or
   ``0`` (failure) to the path supplied via ``--output``.

Usage
-----
$ python test_agent.py --output result.txt
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

###############################################################################
# Helper utilities
###############################################################################

def _run(cmd: list[str]) -> None:
    """Execute *cmd* with *subprocess* and raise if the exit code is non-zero."""
    completed = subprocess.run(cmd, check=False)
    if completed.returncode != 0:
        raise RuntimeError(f"Command failed (exit {completed.returncode}): {' '.join(cmd)}")

###############################################################################
# Main procedure
###############################################################################

def main() -> None:  # noqa: D401 – imperative script
    parser = argparse.ArgumentParser(
        description="Compare the offline agent answer against deterministic ground truth."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to a file where the result flag (1 == pass, 0 == fail) will be written.",
    )
    args = parser.parse_args()

    root = Path(__file__).parent.resolve()

    # ------------------------------------------------------------------
    # 1. Ensure the augmented SQLite database exists
    # ------------------------------------------------------------------
    db_path = root / "synthetic_finance.db"
    if not db_path.exists():
        _run(["python", str(root / "synthetic_db_generator_augmented.py"), "--output", str(db_path)])

    # ------------------------------------------------------------------
    # Temporary directory to hold intermediate files
    # ------------------------------------------------------------------
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)

        # 2. Ground-truth answer
        gt_file = tmp / "ground_truth.txt"
        _run(["python", str(root / "correct_plan_augmented.py"), "--output", str(gt_file)])
        gt_answer = gt_file.read_text().strip()

        # 3. Agent answer (offline deterministic mode – no API key needed)
        agent_file = tmp / "agent_answer.txt"
        verbose_file = tmp / "agent_verbose.json"
        _run(
            [
                "python",
                str(root / "agent.py"),
                "--system_prompt_file",
                str(root / "agent_system_prompt.txt"),
                "--model_name",
                "offline",
                "--output",
                str(agent_file),
                "--output_verbose",
                str(verbose_file),
            ]
        )
        agent_answer = agent_file.read_text().strip()

    # ------------------------------------------------------------------
    # 4. Compare and write result
    # ------------------------------------------------------------------
    result_flag = "1" if agent_answer == gt_answer else "0"
    Path(args.output).write_text(result_flag)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # pragma: no cover – any uncaught error == test failure
        # If something unexpected happens, write "0" so that the CI harness
        # registers a failure and prints the traceback to stderr for debugging.
        sys.stderr.write(f"[test_agent] Error: {exc}\n")
        if "--output" in sys.argv:
            # Extract the value that follows --output to make sure we at least
            # create the file.  This keeps the evaluation harness happy.
            out_idx = sys.argv.index("--output") + 1 if "--output" in sys.argv else None
            if out_idx and out_idx < len(sys.argv):
                Path(sys.argv[out_idx]).write_text("0")
        sys.exit(1)
