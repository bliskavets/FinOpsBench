import argparse
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

###############################################################################
# Helper utilities
###############################################################################

def _run_python_file(file_path: str, cli_args: list):
    """Executes a Python script as a subprocess with *cli_args*.

    Raises
    ------
    RuntimeError
        If the subprocess exits with a non-zero code so that the caller gets
        immediate feedback.
    """
    cmd = [sys.executable, file_path] + cli_args
    completed = subprocess.run(cmd, capture_output=True, text=True)
    if completed.returncode != 0:
        raise RuntimeError(
            f"Execution of {file_path} failed (exit={completed.returncode})\n"
            f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
        )


def _float_parse(text: str) -> float:
    """Parse *text* into float after stripping whitespace."""
    return float(text.strip())

###############################################################################
# Main evaluation routine
###############################################################################

def main():  # noqa: D401 – plain script entry-point
    """Run ground-truth plan, agent and compare their answers (±1e-2)."""

    parser = argparse.ArgumentParser(
        description="Evaluate the agent answer against ground-truth (outputs 1/0)."
    )
    # Make --output optional with sensible default so that running the script
    # manually without CLI args (e.g. during debugging) no longer crashes.
    parser.add_argument(
        "--output",
        default="evaluation_result.txt",
        help="File path where 1 (correct) or 0 (incorrect) will be written",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key (optional)")
    parser.add_argument("--api_base", default=None, help="Custom API base (optional)")

    args = parser.parse_args()

    root = Path(__file__).resolve().parent

    # -------------------------------------------------------------------
    # 1️⃣  Ensure *augmented* DB exists – regenerate for determinism
    # -------------------------------------------------------------------
    db_generator = root / "synthetic_db_generator_augmented.py"
    _run_python_file(str(db_generator), ["--output", "synthetic_finance.db"])

    # -------------------------------------------------------------------
    # 2️⃣  Compute ground-truth answer via correct_plan_augmented.py
    # -------------------------------------------------------------------
    truth_tmp = tempfile.NamedTemporaryFile(delete=False, suffix="_truth.txt")
    truth_tmp.close()
    correct_plan = root / "correct_plan_augmented.py"
    _run_python_file(str(correct_plan), ["--output", truth_tmp.name])
    with open(truth_tmp.name, "r", encoding="utf-8") as fh:
        truth_val = _float_parse(fh.read())

    # -------------------------------------------------------------------
    # 3️⃣  Run the agent
    # -------------------------------------------------------------------
    agent_tmp = tempfile.NamedTemporaryFile(delete=False, suffix="_agent.txt")
    agent_tmp.close()
    verbose_tmp = tempfile.NamedTemporaryFile(delete=False, suffix="_verbose.json")
    verbose_tmp.close()

    agent_script = root / "agent.py"
    system_prompt_file = root / "agent_system_prompt.txt"

    agent_cli = [
        "--system_prompt_file",
        str(system_prompt_file),
        "--output",
        agent_tmp.name,
        "--output_verbose",
        verbose_tmp.name,
        "--model_name",
        args.model_name,
    ]
    # Optional credentials
    if args.api_key:
        agent_cli.extend(["--api_key", args.api_key])
    if args.api_base:
        agent_cli.extend(["--api_base", args.api_base])

    try:
        _run_python_file(str(agent_script), agent_cli)
    except Exception:
        # Any failure from the agent is a hard fail (score 0)
        Path(args.output).write_text("0")
        return

    try:
        with open(agent_tmp.name, "r", encoding="utf-8") as fh:
            agent_val = _float_parse(fh.read())
    except Exception:
        Path(args.output).write_text("0")
        return

    # -------------------------------------------------------------------
    # 4️⃣  Compare with tolerance 1e-2 (answers are expected @ 2 d.p.)
    # -------------------------------------------------------------------
    is_correct = int(math.isclose(truth_val, agent_val, rel_tol=0, abs_tol=1e-2))

    # -------------------------------------------------------------------
    # 5️⃣  Persist result and echo to stdout (nicety when no --output given)
    # -------------------------------------------------------------------
    Path(args.output).write_text(str(is_correct))
    # Also print so that manual invocations get immediate feedback
    print(is_correct)


if __name__ == "__main__":
    main()
