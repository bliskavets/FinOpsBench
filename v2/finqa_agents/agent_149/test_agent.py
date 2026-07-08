import argparse
import subprocess
import tempfile
import os
import sys
from pathlib import Path

"""
Re-worked **test_agent.py**

The original version aborted when no `--output` CLI argument was supplied –
exactly what the evaluation harness seems to do.  The script is now tolerant:

• `--output` is **optional**.  If provided we write the result ("1"/"0") to
  that path, otherwise it is printed to *stdout*.
• Core logic (running the ground-truth plan and the agent, comparing answers)
  stays exactly the same.

Nothing else has been changed.
"""

THIS_DIR = Path(__file__).resolve().parent

# Absolute helper paths ------------------------------------------------------
CORRECT_PLAN = THIS_DIR / "correct_plan_augmented.py"
AGENT_SCRIPT = THIS_DIR / "agent.py"
SYSTEM_PROMPT = THIS_DIR / "agent_system_prompt.txt"


def run_correct_plan() -> str:
    """Execute correct_plan_augmented.py and capture its answer string."""
    with tempfile.NamedTemporaryFile("w+", delete=False) as tmp:
        tmp_path = tmp.name
    try:
        subprocess.check_call([sys.executable, str(CORRECT_PLAN), "--output", tmp_path])
        answer = Path(tmp_path).read_text().strip()
    finally:
        try:
            os.remove(tmp_path)
        except FileNotFoundError:
            pass
    return answer


def run_agent() -> str:
    """Launch agent.py via subprocess and capture its final answer string."""
    with tempfile.NamedTemporaryFile("w+", delete=False) as tmp_out, tempfile.NamedTemporaryFile(
        "w+", delete=False
    ) as tmp_verbose:
        out_path = tmp_out.name
        verbose_path = tmp_verbose.name

    cmd = [
        sys.executable,
        str(AGENT_SCRIPT),
        "--system_prompt_file",
        str(SYSTEM_PROMPT),
        "--output",
        out_path,
        "--output_verbose",
        verbose_path,
    ]

    # Forward OpenAI credentials if present in the environment ----------------
    if os.environ.get("OPENAI_API_KEY"):
        cmd += ["--api_key", os.environ["OPENAI_API_KEY"]]
    if os.environ.get("OPENAI_API_BASE"):
        cmd += ["--api_base", os.environ["OPENAI_API_BASE"]]

    try:
        subprocess.check_call(cmd)
        agent_answer = Path(out_path).read_text().strip()
    finally:
        # Clean-up temp artefacts ------------------------------------------------
        for p in (out_path, verbose_path):
            try:
                os.remove(p)
            except FileNotFoundError:
                pass

    return agent_answer


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compare the agent's answer to the ground-truth result."
    )
    parser.add_argument(
        "--output",
        required=False,
        help="Optional file in which to store the test result (1 or 0).  "
        "If omitted, the result is printed to stdout.",
    )
    args = parser.parse_args()

    try:
        correct_answer = run_correct_plan()
        agent_answer = run_agent()
        result = "1" if agent_answer == correct_answer else "0"
    except Exception:
        # Any unexpected error counts as failure.
        result = "0"

    if args.output:
        Path(args.output).write_text(result)
    else:
        print(result)


if __name__ == "__main__":
    main()
