import argparse
import subprocess
import sys
import tempfile
from pathlib import Path
import os

###############################################################################
# test_agent.py (fixed version)
# --------------------------------
# This harness rebuilds the synthetic DB, obtains the *ground-truth* answer
# using the deterministic plan, then runs the LLM agent and compares results.
#
# Behaviour change vs. previous version:
# • The --output argument is now OPTIONAL. If the caller does not provide it
#   we simply print the comparison result ("1" for pass, "0" for fail) to
#   stdout.  If the flag *is* provided we also persist the same flag value to
#   the given file path so that the original contract still works.
###############################################################################

def run_py(module_path: Path, args: list[str]) -> str:
    """Execute a Python file in a subprocess and return its stdout (stripped).
    Raises RuntimeError on non-zero exit status so that upstream callers can
    short-circuit if any step fails.
    """
    cmd = [sys.executable, str(module_path)] + args
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(
            f"Command failed: {' '.join(cmd)}\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}"
        )
    return result.stdout.strip()


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare agent answer vs. ground truth.")
    parser.add_argument("--output", help="Optional file to write 1 (pass) or 0 (fail)")
    # Optional parameters forwarded to the agent
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    root = Path(__file__).parent.resolve()

    # ------------------------------------------------------------------
    # 1) (Re)build the augmented synthetic DB so that both ground-truth and
    #    agent operate on an identical dataset.
    # ------------------------------------------------------------------
    run_py(root / "synthetic_db_generator_augmented.py", ["--output", "synthetic_finance.db"])

    # ------------------------------------------------------------------
    # 2) Ground-truth calculation via the deterministic plan
    # ------------------------------------------------------------------
    correct_file = Path(tempfile.mkstemp(suffix="_correct.txt")[1])
    run_py(root / "correct_plan_augmented.py", ["--output", str(correct_file)])
    correct_answer = correct_file.read_text().strip()

    # ------------------------------------------------------------------
    # 3) Run the LLM agent
    # ------------------------------------------------------------------
    agent_answer_file = Path(tempfile.mkstemp(suffix="_agent.txt")[1])
    verbose_file = Path(tempfile.mkstemp(suffix="_verbose.json")[1])

    agent_args = [
        "--system_prompt_file", str(root / "agent_system_prompt.txt"),
        "--output", str(agent_answer_file),
        "--output_verbose", str(verbose_file),
        "--model_name", args.model_name,
    ]
    if args.api_key is not None:
        agent_args += ["--api_key", args.api_key]
    if args.api_base is not None:
        agent_args += ["--api_base", args.api_base]

    try:
        run_py(root / "agent.py", agent_args)
    except RuntimeError as exc:
        print(f"Agent execution failed: {exc}", file=sys.stderr)
        comparison_flag = "0"
    else:
        agent_answer = Path(agent_answer_file).read_text().strip()
        comparison_flag = "1" if agent_answer == correct_answer else "0"

    # ------------------------------------------------------------------
    # 4) Emit / persist result depending on CLI usage
    # ------------------------------------------------------------------
    if args.output:
        Path(args.output).write_text(comparison_flag)
    else:
        print(comparison_flag)


if __name__ == "__main__":
    main()
