import argparse
import subprocess
import sys
from pathlib import Path
import tempfile

ROOT_DIR = Path(__file__).resolve().parent


def run_cmd(cmd_list):
    """Run a command in a subprocess and capture stderr/stdout (silently)."""
    result = subprocess.run(cmd_list, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(
            f"Command {' '.join(cmd_list)} failed with code {result.returncode}\n"
            f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}"
        )
    return result.stdout


def ensure_database():
    """Regenerate (or freshly generate) the augmented synthetic database."""
    db_path = ROOT_DIR / "synthetic_finance.db"
    cmd = [
        sys.executable,
        str(ROOT_DIR / "synthetic_db_generator_augmented.py"),
        "--output",
        str(db_path),
    ]
    run_cmd(cmd)


def produce_correct_answer(tmp_path: Path) -> str:
    answer_file = tmp_path / "gold.txt"
    cmd = [
        sys.executable,
        str(ROOT_DIR / "correct_plan_augmented.py"),
        "--output",
        str(answer_file),
    ]
    run_cmd(cmd)
    return answer_file.read_text().strip()


def run_agent(tmp_path: Path) -> str:
    output_file = tmp_path / "agent.txt"
    verbose_file = tmp_path / "agent_verbose.json"

    # Use empty API key so that agent.py falls back to deterministic logic –
    # this keeps the test self-contained and independent from external LLMs.
    cmd = [
        sys.executable,
        str(ROOT_DIR / "agent.py"),
        "--system_prompt_file",
        str(ROOT_DIR / "agent_system_prompt.txt"),
        "--model_name",
        "dummy-model",  # any value – will not be used
        "--api_key",
        "",  # empty string triggers deterministic path
        "--output",
        str(output_file),
        "--output_verbose",
        str(verbose_file),
    ]
    run_cmd(cmd)
    return output_file.read_text().strip()


def main():
    parser = argparse.ArgumentParser(description="Verify agent answer matches gold answer")
    parser.add_argument("--output", help="File to write 1 (pass) or 0 (fail)")
    args = parser.parse_args()

    # Use a temporary sandbox directory for intermediate artefacts so that the
    # repository remains clean even when the script is executed repeatedly.
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)

        # 1️⃣  Create (or refresh) the augmented DB.
        ensure_database()

        # 2️⃣  Generate answers.
        correct_answer = produce_correct_answer(tmp_path)
        agent_answer = run_agent(tmp_path)

        # 3️⃣  Compare – case-insensitive and stripped of surrounding whitespace.
        passed = int(correct_answer.lower().strip() == agent_answer.lower().strip())

        if args.output:
            Path(args.output).write_text(str(passed))
        else:
            # When no --output flag is supplied, just print to stdout so the
            # calling process can capture the exit status without an error.
            print(passed)


if __name__ == "__main__":
    main()