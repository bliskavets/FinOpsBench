import argparse
import subprocess
import sys
from pathlib import Path


def run_py(script: str, *args):
    """Execute a Python helper script that lives in the *same* directory as
    this file.  Any *args are forwarded directly to the child process.
    The call raises ``CalledProcessError`` if the child exits with non–zero
    status so that CI immediately surfaces failures.
    """
    script_path = Path(__file__).with_name(script)
    subprocess.run([sys.executable, str(script_path), *args], check=True)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Grading harness for the synthetic-finance QA environment.  "
            "Runs the reference solution and the candidate agent, then "
            "compares their answers.  Prints ‘1’ for success and ‘0’ for "
            "failure.  If --output is provided the same value is also "
            "written to that file."
        )
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Optional file to which the pass/fail flag (1/0) will be written.",
    )
    args = parser.parse_args()

    root_dir = Path(__file__).parent

    # ------------------------------------------------------------------
    # 1️⃣  Ensure the *augmented* SQLite DB exists (deterministically)
    # ------------------------------------------------------------------
    run_py("synthetic_db_generator_augmented.py")  # produces synthetic_finance.db

    # ------------------------------------------------------------------
    # 2️⃣  Obtain the ground-truth answer via our *reference* plan
    # ------------------------------------------------------------------
    correct_path = root_dir / "_correct_answer.txt"
    run_py("correct_plan_augmented.py", "--output", str(correct_path))

    # ------------------------------------------------------------------
    # 3️⃣  Execute the agent in deterministic **offline** mode
    # ------------------------------------------------------------------
    agent_answer_path = root_dir / "_agent_answer.txt"
    agent_verbose_path = root_dir / "_agent_verbose.json"

    run_py(
        "agent.py",
        "--system_prompt_file",
        str(root_dir / "agent_system_prompt.txt"),
        "--output",
        str(agent_answer_path),
        "--output_verbose",
        str(agent_verbose_path),
        "--model_name",
        "offline_tool_agent",  # guarantees no external API calls
    )

    # ------------------------------------------------------------------
    # 4️⃣  Compare the answers (whitespace-insensitive)
    # ------------------------------------------------------------------
    correct = correct_path.read_text().strip()
    candidate = agent_answer_path.read_text().strip()
    passed = int(correct == candidate)

    # ------------------------------------------------------------------
    # 5️⃣  Emit result (stdout *and* file when requested)
    # ------------------------------------------------------------------
    if args.output:
        Path(args.output).write_text(str(passed))
    else:
        # Fallback – print to stdout so that the harness can still capture it
        print(passed)


if __name__ == "__main__":
    main()
