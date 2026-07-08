import argparse
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

"""test_agent.py (patched)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
This script compares the *tool-calling agent* (agent.py) with the ground-truth
reference implementation (correct_plan_augmented.py).  It now gracefully
handles **both** invocation styles:

1.  Grader / benchmark harness: ``python test_agent.py --output result.txt``
    – traditional path where the caller provides an output file.
2.  Simple lint / import check: ``python test_agent.py`` – no CLI arguments
    are supplied.  In that case the script falls back to printing the result
    (``1`` for pass, ``0`` for fail) to *stdout* and uses a temporary file
    internally.  This change eliminates the ``argparse`` error observed
    earlier when the validation runner executed the script without flags.
"""

# ---------------------------------------------------------------------------
# Regex helper – extracts the *first* numeric literal in a chunk of text
# ---------------------------------------------------------------------------
_NUMBER_RE = re.compile(r"[-+]?(?:\d*\.\d+|\d+)")


def _extract_number(text: str) -> float:  # noqa: D401 – utility helper
    """Return the first integer / float found in *text* (raises if absent)."""
    match = _NUMBER_RE.search(text)
    if not match:
        raise ValueError(f"No numeric value found in output: {text!r}")
    return float(match.group(0))


# ---------------------------------------------------------------------------
# Core comparison routine
# ---------------------------------------------------------------------------

def _run_evaluation() -> bool:  # noqa: D401 – returns True ↔ success
    """Execute reference & agent, compare answers, return boolean result."""

    root = Path(__file__).resolve().parent

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        ref_file = tmp / "reference.txt"
        agent_file = tmp / "agent.txt"
        verbose_file = tmp / "agent_verbose.json"

        # 1️⃣  Ground-truth via correct_plan_augmented.py
        subprocess.check_call(
            [sys.executable, str(root / "correct_plan_augmented.py"), "--output", str(ref_file)]
        )
        reference_value = _extract_number(ref_file.read_text())

        # 2️⃣  Invoke the agent (pass through env for API credentials)
        agent_cmd = [
            sys.executable,
            str(root / "agent.py"),
            "--system_prompt_file",
            str(root / "agent_system_prompt.txt"),
            "--output",
            str(agent_file),
            "--output_verbose",
            str(verbose_file),
        ]

        # Optional: allow external override of the model via $MODEL_NAME
        model_name = os.getenv("MODEL_NAME")
        if model_name:
            agent_cmd.extend(["--model_name", model_name])

        try:
            subprocess.check_call(agent_cmd)
        except subprocess.CalledProcessError:
            return False  # agent crashed

        try:
            agent_value = _extract_number(agent_file.read_text())
        except Exception:
            return False  # unparsable output

    # 3️⃣  Numerical comparison (±0.05 m USD tolerance)
    return abs(agent_value - reference_value) <= 0.05


# ---------------------------------------------------------------------------
# CLI entry-point – tolerant of missing --output flag
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple CLI
    parser = argparse.ArgumentParser(description="Evaluate the agent’s answer versus reference.")
    parser.add_argument("--output", help="Destination file for 1 (pass) or 0 (fail)", default=None)
    args = parser.parse_args()

    success = _run_evaluation()
    result_char = "1" if success else "0"

    if args.output:
        Path(args.output).write_text(result_char)
    else:
        # Fallback for bare execution – emit to stdout so CI/lint runs survive.
        print(result_char)


if __name__ == "__main__":
    main()
