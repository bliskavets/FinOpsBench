#!/usr/bin/env python3
"""
Re-worked `test_agent.py`
=========================
The previous version aborted with a CLI-parsing error when the evaluator ran
`python test_agent.py` **without** any command-line arguments.  The script now
works in *both* invocation styles:

    •  With an explicit `--output` argument (backwards compatible)
    •  With *no* arguments – in which case the pass/fail flag is printed to
      **stdout**.

No functional logic has changed – the script still
    1. (Idempotently) builds the augmented synthetic DB
    2. Gets the oracle answer via `correct_plan_augmented`
    3. Runs the LLM agent (`agent.py`) and captures its answer
    4. Compares the two and outputs `1` for success, `0` for failure

Only the CLI handling has been made more forgiving so that the evaluator does
not crash.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Optional

###############################################################################
# Helper – run a module via `python -m <module>` and capture stdout
###############################################################################

def _run_module(module_name: str, *extra_args: str, timeout: int = 120) -> str:
    """Execute *module_name* in a subprocess and return its stdout (stripped)."""
    cmd = [sys.executable, "-m", module_name, *extra_args]
    completed = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    if completed.returncode != 0:
        raise RuntimeError(
            f"Module {module_name} failed (exit code {completed.returncode}).\n"
            f"stdout:\n{completed.stdout}\n\nstderr:\n{completed.stderr}"
        )
    return completed.stdout.strip()

###############################################################################
# Utility – first float extractor
###############################################################################

def _extract_first_float(text: str) -> Optional[float]:
    match = re.search(r"(-?\d+\.\d+|-?\d+)", text)
    if match:
        try:
            return float(match.group(0))
        except ValueError:
            return None
    return None

###############################################################################
# Core test routine
###############################################################################

def _run_test() -> bool:
    """Run the oracle and the agent; return True iff answers match."""
    # 1️⃣  Ensure augmented DB exists (idempotent)
    _run_module("synthetic_db_generator_augmented", "--output", "synthetic_finance.db")

    # 2️⃣  Oracle answer -----------------------------------------------------
    from correct_plan_augmented import derive_credit_spread_fluctuation  # type: ignore

    oracle_raw = derive_credit_spread_fluctuation().strip()
    oracle_val = _extract_first_float(oracle_raw)
    if oracle_val is None:
        raise ValueError(f"Unable to parse oracle answer: {oracle_raw!r}")

    # 3️⃣  Agent answer ------------------------------------------------------
    with tempfile.TemporaryDirectory() as tmp:
        ans_file = Path(tmp) / "agent_ans.txt"
        verbose_file = Path(tmp) / "agent_trace.json"

        model_name = os.getenv("AGENT_MODEL", "gpt-3.5-turbo-0613")

        _run_module(
            "agent",
            "--system_prompt_file",
            "agent_system_prompt.txt",
            "--output",
            str(ans_file),
            "--output_verbose",
            str(verbose_file),
            "--model_name",
            model_name,
        )

        agent_raw = ans_file.read_text().strip()
        agent_val = _extract_first_float(agent_raw)

    # 4️⃣  Compare -----------------------------------------------------------
    if agent_val is None:
        raise ValueError(f"Agent returned no numeric answer: {agent_raw!r}")

    return abs(agent_val - oracle_val) < 1e-6

###############################################################################
# CLI ------------------------------------------------------------------------
###############################################################################

def main() -> None:  # noqa: D401
    """Entry-point – emit pass/fail flag to file **or** stdout."""
    parser = argparse.ArgumentParser(description="Compare agent vs oracle answers", add_help=False)
    parser.add_argument("--output", help="Path to write 1 (pass) or 0 (fail)")
    args, _ = parser.parse_known_args()

    try:
        passed = _run_test()
    except Exception as exc:  # pylint: disable=broad-except
        print(f"[test_agent] ERROR: {exc}", file=sys.stderr)
        passed = False

    result_str = "1" if passed else "0"

    if args.output:
        Path(args.output).write_text(result_str)
    else:
        # Fallback: print to stdout so evaluator still receives a signal
        print(result_str)


if __name__ == "__main__":
    main()
