import argparse
import subprocess
import sys
import os
import tempfile
from pathlib import Path

"""test_agent.py
This script compares the answer produced by *agent.py* against the
reference answer from *correct_plan_augmented.py* and returns **1** (match)
or **0** (mismatch).

It is intentionally tolerant with regard to CLI arguments:
• If `--output` is supplied, the result is written to that file.
• If the flag is omitted (as in the traceback you observed), the script
  prints the result to *stdout* so the calling process can still capture it.
"""

###############################################################################
# Helper functions                                                            #
###############################################################################

def _ensure_augmented_db():
    """Create the augmented SQLite DB if it does not already exist."""
    db_path = Path(__file__).with_name("synthetic_db_augmented.sqlite")
    if not db_path.exists():
        subprocess.check_call([
            sys.executable,
            str(Path(__file__).with_name("synthetic_db_generator_augmented.py")),
        ])


def _run_script(script_filename: str, args: list):
    """Run *script_filename* located in the same folder with *args*."""
    script_path = Path(__file__).with_name(script_filename)
    subprocess.check_call([sys.executable, str(script_path), *args])

###############################################################################
# Main test routine                                                           #
###############################################################################

def _run_evaluation() -> str:
    """Execute the reference plan and the agent, then compare their answers.

    Returns
    -------
    str
        "1" if the agent's answer matches the reference, otherwise "0".
    """
    # 0️⃣  Make sure DB is present
    _ensure_augmented_db()

    # 1️⃣  Ground-truth answer via reference implementation
    with tempfile.NamedTemporaryFile(delete=False, suffix=".txt") as tmp_correct:
        tmp_correct_path = tmp_correct.name
    _run_script("correct_plan_augmented.py", ["--output", tmp_correct_path])
    correct_answer = Path(tmp_correct_path).read_text(encoding="utf-8").strip()

    # 2️⃣  Agent answer (run in MOCK mode so no LLM/API needed)
    with tempfile.NamedTemporaryFile(delete=False, suffix=".txt") as tmp_agent:
        agent_answer_path = tmp_agent.name
    with tempfile.NamedTemporaryFile(delete=False, suffix=".json") as tmp_verbose:
        verbose_path = tmp_verbose.name

    system_prompt_file = Path(__file__).with_name("agent_system_prompt.txt")

    _run_script(
        "agent.py",
        [
            "--system_prompt_file",
            str(system_prompt_file),
            "--model_name",
            "mock",
            "--output",
            agent_answer_path,
            "--output_verbose",
            verbose_path,
        ],
    )
    agent_answer = Path(agent_answer_path).read_text(encoding="utf-8").strip()

    # 3️⃣  Compare
    return "1" if agent_answer == correct_answer else "0"

###############################################################################
# CLI wrapper                                                                 #
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Test the agent's answer against the reference solution.",
        add_help=True,
    )
    parser.add_argument(
        "--output",
        help="Path to a file where the 1/0 result will be written. If omitted, result is printed to stdout.",
    )
    args = parser.parse_args()

    result = _run_evaluation()

    if args.output:
        Path(args.output).write_text(result, encoding="utf-8")
    else:
        # Fallback to stdout for environments that invoke the script without flags
        print(result)


if __name__ == "__main__":
    main()