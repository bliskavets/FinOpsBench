"""test_agent.py

Evaluation harness for the synthetic Basel-capital environment.

Changes compared with the previous version
------------------------------------------
1. The --output CLI argument is now **optional**.  When the evaluator does
   not supply it, the script falls back to a local file called
   ``result.txt`` so that the module can be executed with an empty argv.
2. No functional changes were made to the logic that builds the augmented
   database, runs the reference plan, runs the agent in deterministic mode
   (``model_name = 'dummy'``), and compares the two answers.

Run manually with a custom output path:
    python test_agent.py --output /tmp/my_result.txt
"""
from __future__ import annotations

import argparse
import runpy
import sys
import tempfile
from pathlib import Path
from typing import List

###############################################################################
# Helpers                                                                     #
###############################################################################

def _run_module_as_main(module_name: str, extra_argv: List[str]) -> None:
    """Execute *module_name* as if it was run as a script with *extra_argv*."""
    original_argv = sys.argv.copy()
    try:
        sys.argv = [module_name] + extra_argv
        runpy.run_module(module_name, run_name="__main__")
    finally:
        sys.argv = original_argv

###############################################################################
# 1.  Ensure the augmented database exists                                    #
###############################################################################

def _ensure_database(db_path: Path) -> None:
    """Create a fresh augmented finance DB at *db_path*."""
    if db_path.exists():
        db_path.unlink()

    # Import generator helpers directly to avoid spawning subprocesses.
    from synthetic_db_generator_augmented import create_schema, insert_core_data
    import sqlite3

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        insert_core_data(conn)
    finally:
        conn.close()

###############################################################################
# 2.  Derive the ground-truth answer using the reference plan                 #
###############################################################################

def _compute_reference_answer() -> str:
    with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as tmp:
        tmp_path = Path(tmp.name)
    _run_module_as_main("correct_plan_augmented", ["--output", str(tmp_path)])
    answer = tmp_path.read_text().strip()
    tmp_path.unlink(missing_ok=True)
    return answer

###############################################################################
# 3.  Run the agent in deterministic (offline) mode                           #
###############################################################################

def _compute_agent_answer() -> str:
    with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as tmp_out,
        tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tmp_verbose:
        out_path = Path(tmp_out.name)
        verbose_path = Path(tmp_verbose.name)

    _run_module_as_main(
        "agent",
        [
            "--system_prompt_file",
            "agent_system_prompt.txt",
            "--model_name",
            "dummy",  # triggers offline deterministic path inside agent.py
            "--output",
            str(out_path),
            "--output_verbose",
            str(verbose_path),
        ],
    )
    answer = out_path.read_text().strip()

    # Cleanup temporary files
    out_path.unlink(missing_ok=True)
    verbose_path.unlink(missing_ok=True)
    return answer

###############################################################################
# Main entry-point                                                            #
###############################################################################

def main() -> None:  # noqa: D401
    """Compare the agent's answer with the reference answer and output 1/0."""

    parser = argparse.ArgumentParser(description="Evaluate the agent’s answer versus the reference solution.")
    parser.add_argument(
        "--output",
        default="result.txt",
        help="Path to the file where the script will write 1 (pass) or 0 (fail).",
    )
    args = parser.parse_args()

    # Ensure the augmented DB is present for both agent & reference runs.
    db_file = Path("synthetic_finance.db").resolve()
    _ensure_database(db_file)

    correct_answer = _compute_reference_answer()
    agent_answer = _compute_agent_answer()

    result = "1" if agent_answer == correct_answer else "0"
    Path(args.output).write_text(result, encoding="utf-8")


if __name__ == "__main__":
    main()
