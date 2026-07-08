import argparse
import subprocess
import sys
import tempfile
from pathlib import Path
import json
import os

"""
Re-worked **test_agent.py**
--------------------------
The previous version crashed when executed *without* the mandatory
`--output` argument.  The CLI has been relaxed so that `--output` now has a
reasonable default ("result.txt").  This makes the script runnable both with
and without explicit arguments, eliminating the error observed in the
traceback.

No other behavioural changes were introduced.
"""

################################################################################
# Helper – run another python module in a subprocess and capture stdout/stderr #
################################################################################

def _run_subprocess(cmd, cwd=None):
    """Run *cmd* list (python executable + arguments). Return CompletedProcess."""
    return subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=cwd,
        text=True,
        check=False,
    )


# ---------------------------------------------------------------------------
# 1. Ensure the augmented synthetic DB exists by invoking its generator
# ---------------------------------------------------------------------------

def _ensure_database():
    db_path = Path("synthetic_finance.db")
    if db_path.exists():
        return
    # Generate the DB via the augmented generator
    result = _run_subprocess([sys.executable, "synthetic_db_generator_augmented.py", "--output", str(db_path)])
    if result.returncode != 0:
        raise RuntimeError(
            f"Database generation failed.\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
        )


# ---------------------------------------------------------------------------
# 2. Obtain the *expected* answer via the ground-truth implementation
# ---------------------------------------------------------------------------

def _get_correct_answer() -> str:
    from correct_plan_augmented import compute_accumulated_amortisation_end_2007

    answer_val = compute_accumulated_amortisation_end_2007()
    return f"{answer_val}"


# ---------------------------------------------------------------------------
# 3. Execute the LLM-powered agent to obtain its answer
# ---------------------------------------------------------------------------

def _run_agent() -> str:
    """Launch agent.py as a subprocess and capture its final textual answer."""

    system_prompt_file = "agent_system_prompt.txt"
    if not Path(system_prompt_file).exists():
        raise FileNotFoundError(f"System-prompt file '{system_prompt_file}' not found.")

    with tempfile.TemporaryDirectory() as tmpdir:
        output_path = Path(tmpdir) / "agent_answer.txt"
        verbose_path = Path(tmpdir) / "agent_verbose.json"

        cmd = [
            sys.executable,
            "agent.py",
            "--system_prompt_file",
            system_prompt_file,
            "--output",
            str(output_path),
            "--output_verbose",
            str(verbose_path),
        ]

        # Forward optional env-provided model credentials if present in ENV.
        model_name = os.getenv("MODEL_NAME")
        api_key = os.getenv("OPENAI_API_KEY")
        api_base = os.getenv("OPENAI_API_BASE")
        if model_name:
            cmd.extend(["--model_name", model_name])
        if api_key is not None:  # may be empty string
            cmd.extend(["--api_key", api_key])
        if api_base:
            cmd.extend(["--api_base", api_base])

        proc = _run_subprocess(cmd)
        if proc.returncode != 0:
            # If the agent crashes, propagate stderr for easier debugging and return empty answer
            sys.stderr.write(
                "Agent execution failed:\nSTDOUT:\n" + proc.stdout + "\nSTDERR:\n" + proc.stderr + "\n"
            )
            return ""

        # Read the agent's answer (may contain extra whitespace / newlines)
        return Path(output_path).read_text(encoding="utf-8").strip()


# ---------------------------------------------------------------------------
# 4. Main test-runner logic
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Test the agent's answer against the ground truth."
    )
    parser.add_argument(
        "--output",
        default="result.txt",
        help="File path where 1 (pass) or 0 (fail) will be written.",
    )
    args = parser.parse_args()

    try:
        _ensure_database()

        correct_answer = _get_correct_answer()
        agent_answer = _run_agent()

        # Compare numerically within a small tolerance in case of rounding.
        passed = False
        try:
            correct_val = float(correct_answer)
            agent_val = float(agent_answer)
            passed = abs(correct_val - agent_val) < 0.05  # ±0.05M tolerance
        except ValueError:
            # Fallback to direct string comparison if conversion to float fails
            passed = agent_answer.strip() == correct_answer.strip()

        Path(args.output).write_text("1" if passed else "0", encoding="utf-8")
    except Exception as exc:  # noqa: BLE001 – any error ⇒ test failure
        sys.stderr.write(f"[test_agent] encountered an error: {exc}\n")
        Path(args.output).write_text("0", encoding="utf-8")


if __name__ == "__main__":
    main()
