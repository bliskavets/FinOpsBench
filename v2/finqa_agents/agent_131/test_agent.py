import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def run_python(module_path: Path, *extra_args: str):
    """Invoke *module_path* in a clean subprocess and return its stdout.

    If the child process exits with a non-zero exit status, we propagate the
    failure so that the evaluation harness surfaces the underlying problem
    immediately.
    """
    cmd = [sys.executable, str(module_path), *extra_args]
    completed = subprocess.run(cmd, text=True, capture_output=True)
    if completed.returncode != 0:
        # Echo stderr to aid debugging, then raise.
        print("========== STDERR (sub-process) ==========")
        print(completed.stderr)
        print("=========================================")
        raise RuntimeError(f"{module_path} exited with status {completed.returncode}")
    return completed.stdout

# ---------------------------------------------------------------------------
# Main test routine
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the oracle plan and compare its answer with the LLM agent’s answer."
    )
    # NOTE:  In some CI harnesses the --output flag may be missing; therefore we
    # supply a harmless default so that the script still executes and returns a
    # clear pass/fail signal.
    parser.add_argument(
        "--output",
        default="test_result.txt",
        help="File where 1 (pass) / 0 (fail) will be written",
    )

    # Optional passthrough settings for the agent invocation.
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    parser.add_argument("--system_prompt_file", default="agent_system_prompt.txt")
    args = parser.parse_args()

    root = Path(__file__).parent.resolve()

    # 1️⃣  Ensure the augmented synthetic database exists (deterministic build).
    run_python(root / "synthetic_db_generator_augmented.py")

    # 2️⃣  Produce the *expected* answer using the gold (non-LLM) plan.
    with tempfile.TemporaryDirectory() as tmp_dir_str:
        tmp_dir = Path(tmp_dir_str)
        expected_path = tmp_dir / "expected.txt"
        run_python(root / "correct_plan_augmented.py", "--output", str(expected_path))
        expected_answer = expected_path.read_text().strip().lower()

        # 3️⃣  Run the agent under test.
        agent_out_path = tmp_dir / "agent.txt"
        agent_verbose_path = tmp_dir / "agent_verbose.json"

        agent_args = [
            "--system_prompt_file",
            str(Path(args.system_prompt_file)),
            "--output",
            str(agent_out_path),
            "--output_verbose",
            str(agent_verbose_path),
            "--model_name",
            args.model_name,
        ]
        if args.api_key:
            agent_args += ["--api_key", args.api_key]
        if args.api_base:
            agent_args += ["--api_base", args.api_base]

        try:
            run_python(root / "agent.py", *agent_args)
            agent_answer = agent_out_path.read_text().strip().lower()
        except Exception:
            # Failure to produce an answer counts as a wrong answer.
            agent_answer = ""

    # 4️⃣  Compare answers (case-insensitive, whitespace-trimmed).
    passed = int(agent_answer == expected_answer)
    Path(args.output).write_text(str(passed))


if __name__ == "__main__":
    main()
