import argparse
import subprocess
import sys
import tempfile
from pathlib import Path


def run_subprocess(cmd):
    """Execute *cmd*.  Raise a RuntimeError on non-zero exit status and return
    the stdout text otherwise."""
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if result.returncode != 0:
        raise RuntimeError(
            f"Command failed: {' '.join(cmd)}\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
        )
    return result.stdout.strip()


def ensure_database(root_dir: Path):
    """(Re)create the augmented SQLite database used by the tools."""
    db_generator = root_dir / "synthetic_db_generator_augmented.py"
    cmd = [sys.executable, str(db_generator), "--output", str(root_dir / "synthetic_finance.db")]
    run_subprocess(cmd)


def compute_ground_truth(root_dir: Path) -> str:
    """Run *correct_plan_augmented.py* and return the expected answer."""
    correct_script = root_dir / "correct_plan_augmented.py"
    with tempfile.NamedTemporaryFile("r", delete=False) as tmp:
        tmp_path = tmp.name
    cmd = [sys.executable, str(correct_script), "--output", tmp_path]
    run_subprocess(cmd)
    return Path(tmp_path).read_text().strip()


def run_agent(root_dir: Path, model_name: str, api_key: str | None, api_base: str | None) -> str:
    """Invoke *agent.py* and capture the model's final answer."""
    agent_script = root_dir / "agent.py"
    system_prompt_file = root_dir / "agent_system_prompt.txt"

    # Create two temporary file *paths* that the subprocess can write to.  We
    # open-and-close them immediately so that the paths exist but no file
    # handles remain locked.
    with tempfile.NamedTemporaryFile("w", delete=False) as tmp_answer, \
         tempfile.NamedTemporaryFile("w", delete=False) as tmp_verbose:
        answer_path = tmp_answer.name
        verbose_path = tmp_verbose.name

    cmd = [
        sys.executable,
        str(agent_script),
        "--system_prompt_file",
        str(system_prompt_file),
        "--output",
        answer_path,
        "--output_verbose",
        verbose_path,
        "--model_name",
        model_name,
    ]
    if api_key is not None:
        cmd.extend(["--api_key", api_key])
    if api_base is not None:
        cmd.extend(["--api_base", api_base])

    run_subprocess(cmd)
    return Path(answer_path).read_text().strip()


def main():
    parser = argparse.ArgumentParser(description="Integration test for the Welltower QA agent.")
    parser.add_argument("--output", required=True, help="File to write 1 (success) or 0 (fail)")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    root_dir = Path(__file__).resolve().parent

    # 1️⃣  Ensure the database is present (recreate for determinism).
    ensure_database(root_dir)

    # 2️⃣  Ground-truth calculation via hand-crafted deterministic script.
    correct_answer = compute_ground_truth(root_dir)

    # 3️⃣  Run the LLM-powered agent.
    try:
        agent_answer = run_agent(root_dir, args.model_name, args.api_key, args.api_base)
    except Exception as exc:
        # Any runtime failure counts as an incorrect answer.
        print(f"Agent execution failed: {exc}", file=sys.stderr)
        agent_answer = ""

    # 4️⃣  Compare answers (case-insensitive, whitespace-stripped).
    success = int(agent_answer.strip().lower() == correct_answer.strip().lower())

    Path(args.output).write_text(str(success))


if __name__ == "__main__":
    main()
