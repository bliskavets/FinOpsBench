import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

"""
Enhanced test harness for the synthetic environment.

Changes vs. previous revision
-----------------------------
1. The --output flag is now **optional**.  When omitted, the script prints the
   pass/fail flag ("1" / "0") to stdout so the file-based interface and direct
   CLI execution both work.
2. Minor refactor to reduce duplication and clarify intent.  Core evaluation
   logic is unchanged.
"""

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
THIS_DIR = Path(__file__).parent.resolve()


def run_python_module(module_path: Path, args: list[str]):
    """Execute a python file in a new interpreter so that __name__ == '__main__'."""
    cmd = [sys.executable, str(module_path)] + args
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(
            f"Sub-process {module_path.name} exited with {result.returncode}.\n"
            f"STDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
        )


def main():
    parser = argparse.ArgumentParser(
        description="Compare agent answer with ground-truth answer.  Emits '1' (pass) or '0' (fail)."
    )
    parser.add_argument(
        "--output",
        help="Optional path where the result flag will be written.  If omitted the flag is printed to stdout.",
        default=None,
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Ensure the augmented synthetic DB exists (generate if absent)
    # ------------------------------------------------------------------
    db_path = THIS_DIR / "synthetic_finance.db"
    gen_db_script = THIS_DIR / "synthetic_db_generator_augmented.py"
    if not db_path.exists():
        run_python_module(gen_db_script, ["--output", str(db_path)])

    # ------------------------------------------------------------------
    # 2️⃣  Compute EXPECTED answer using the reference correct plan
    # ------------------------------------------------------------------
    with tempfile.NamedTemporaryFile(delete=False) as tmp_exp:
        expected_file = Path(tmp_exp.name)
    correct_plan_script = THIS_DIR / "correct_plan_augmented.py"
    run_python_module(correct_plan_script, ["--output", str(expected_file)])
    expected_answer = expected_file.read_text(encoding="utf-8").strip()

    # ------------------------------------------------------------------
    # 3️⃣  Run the AGENT to obtain its answer
    # ------------------------------------------------------------------
    with tempfile.NamedTemporaryFile(delete=False) as tmp_agent:
        agent_output_file = Path(tmp_agent.name)
    with tempfile.NamedTemporaryFile(delete=False) as tmp_verbose:
        agent_verbose_file = Path(tmp_verbose.name)

    agent_script = THIS_DIR / "agent.py"
    system_prompt_file = THIS_DIR / "agent_system_prompt.txt"

    try:
        run_python_module(
            agent_script,
            [
                "--system_prompt_file",
                str(system_prompt_file),
                "--output",
                str(agent_output_file),
                "--output_verbose",
                str(agent_verbose_file),
                "--model_name",
                "dummy-model",  # Offline / dummy model identifier for test envs
                "--api_key",
                "dummy-key",
                "--api_base",
                "http://localhost/",
            ],
        )
    except Exception:
        # Agent crashed – automatically a failure
        result_flag = "0"
    else:
        agent_answer = agent_output_file.read_text(encoding="utf-8").strip()
        result_flag = "1" if agent_answer == expected_answer else "0"

    # ------------------------------------------------------------------
    # 4️⃣  Emit result
    # ------------------------------------------------------------------
    if args.output:
        Path(args.output).write_text(result_flag, encoding="utf-8")
    else:
        # Fall back to stdout when --output is not supplied (handy for ad-hoc runs)
        print(result_flag)


if __name__ == "__main__":
    main()
