import argparse
import subprocess
import tempfile
from pathlib import Path
import os
import sys

"""test_agent.py

A lightweight harness that
1. Ensures the *augmented* synthetic DB exists (generating it if necessary).
2. Executes the canonical `correct_plan_augmented.py` script to obtain the
   ground-truth answer.
3. Runs the `agent.py` tool-calling LLM agent on the same task.
4. Compares the two answers and returns 1 (match) or 0 (mismatch / error).

The script can be invoked either with the ``--output`` CLI flag – in which case
it writes the integer result to that file – *or* with no flag, in which case it
prints the result to stdout.  This makes the script robust to different
invocation styles used by external evaluation frameworks.
"""

# ---------------------------------------------------------------------------
# Constants & paths (resolved relative to this file)
# ---------------------------------------------------------------------------
THIS_DIR = Path(__file__).resolve().parent
DB_PATH = THIS_DIR / "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def ensure_database() -> None:
    """Create the augmented synthetic database if it does not yet exist."""
    if DB_PATH.exists():
        return  # already present

    gen_script = THIS_DIR / "synthetic_db_generator_augmented.py"
    subprocess.check_call([sys.executable, str(gen_script), "--output", str(DB_PATH)])


def run_correct_plan(tmp_dir: Path) -> str:
    """Run the deterministic ground-truth solver to obtain the expected answer."""
    expected_file = tmp_dir / "expected.txt"
    plan_script = THIS_DIR / "correct_plan_augmented.py"
    subprocess.check_call(
        [sys.executable, str(plan_script), "--output", str(expected_file)]
    )
    return expected_file.read_text().strip()


def run_agent(tmp_dir: Path, model_name: str | None) -> str:
    """Execute the agent and return its produced answer (stripped)."""
    answer_file = tmp_dir / "agent.txt"
    verbose_file = tmp_dir / "agent_verbose.json"
    agent_script = THIS_DIR / "agent.py"
    system_prompt_path = THIS_DIR / "agent_system_prompt.txt"

    cmd = [
        sys.executable,
        str(agent_script),
        "--system_prompt_file",
        str(system_prompt_path),
        "--output",
        str(answer_file),
        "--output_verbose",
        str(verbose_file),
    ]

    if model_name:
        cmd.extend(["--model_name", model_name])

    # Propagate any OpenAI-related environment variables already set by the
    # surrounding evaluation harness, so we do *not* meddle with them here.
    subprocess.check_call(cmd)

    return answer_file.read_text().strip()


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Evaluate the LLM agent's answer against the ground truth."
    )
    parser.add_argument(
        "--output",
        default=None,
        help=(
            "Destination file for the integer result (1=success, 0=failure).  "
            "If omitted, the result is printed to stdout instead."
        ),
    )
    parser.add_argument(
        "--model_name",
        default=None,
        help="Optional model name override passed through to agent.py",
    )
    args = parser.parse_args()

    # 1. Make sure the synthetic DB is present
    try:
        ensure_database()
    except Exception as exc:
        # Catastrophic DB generation failure → automatic failure
        result = 0
        message = f"[test_agent] Error while generating database: {exc}"
        if args.output:
            Path(args.output).write_text(str(result))
        else:
            print(message, file=sys.stderr)
            print(result)
        sys.exit(0)

    # 2. Run evaluation inside a temporary directory so we don't pollute CWD
    success_flag = 0  # pessimistic default
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        try:
            expected_answer = run_correct_plan(tmp_dir)
            agent_answer = run_agent(tmp_dir, args.model_name)
            success_flag = int(expected_answer == agent_answer)
        except Exception as exc:
            # Any runtime error counts as failure – surface the stack-trace for debugging
            print(f"[test_agent] Runtime error: {exc}", file=sys.stderr)
            success_flag = 0

    # 3. Persist / display result
    if args.output:
        Path(args.output).write_text(str(success_flag))
    else:
        print(success_flag)


if __name__ == "__main__":
    main()
