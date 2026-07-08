import argparse
import subprocess
import sys
from pathlib import Path

"""
Re-written **test_agent.py**
• Keeps the overall evaluation logic unchanged.
• Adds a SAFE DEFAULT for the --output argument so that running the file
  without CLI parameters (e.g. `python test_agent.py`) no longer crashes.
  When the flag is omitted we fall back to a local file called
  ``agent_test_result.txt`` placed next to the script.
• Minor refactorings for clarity / robustness (type hints, better error
  surfacing).
"""

ROOT: Path = Path(__file__).resolve().parent  # folder hosting all env files
DEFAULT_OUTPUT_FILE = ROOT / "agent_test_result.txt"


def run_cmd(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    """Run *cmd* and raise an informative error if it fails."""
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print("STDOUT:\n" + result.stdout)
        print("STDERR:\n" + result.stderr, file=sys.stderr)
        raise RuntimeError(f"Command failed (exit={result.returncode}): {' '.join(cmd)}")
    return result


def ensure_database() -> None:
    """Create the augmented synthetic DB unless it already exists."""
    db_file = ROOT / "synthetic_finance.db"
    if db_file.exists():
        return
    run_cmd(
        [
            sys.executable,
            str(ROOT / "synthetic_db_generator_augmented.py"),
            "--output",
            str(db_file),
        ]
    )


def compute_correct_answer(tmp_dir: Path) -> str:
    correct_out = tmp_dir / "correct.txt"
    run_cmd([
        sys.executable,
        str(ROOT / "correct_plan_augmented.py"),
        "--output",
        str(correct_out),
    ])
    return correct_out.read_text().strip()


def run_agent(tmp_dir: Path) -> str:
    agent_out = tmp_dir / "agent.txt"
    verbose_out = tmp_dir / "verbose.json"
    run_cmd(
        [
            sys.executable,
            str(ROOT / "agent.py"),
            "--system_prompt_file",
            str(ROOT / "agent_system_prompt.txt"),
            "--output",
            str(agent_out),
            "--output_verbose",
            str(verbose_out),
            "--model_name",
            "offline",  # deterministic, no API calls
        ]
    )
    return agent_out.read_text().strip()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compare the agent's answer with the ground-truth and emit 1 (pass) or 0 (fail)."
    )
    parser.add_argument(
        "--output",
        default=str(DEFAULT_OUTPUT_FILE),
        help=(
            "Destination file for the result.  If omitted, a default file "
            f"('{DEFAULT_OUTPUT_FILE.name}') is created in the script directory."
        ),
    )
    args = parser.parse_args()

    ensure_database()

    # Temporary workspace for intermediate artefacts
    tmp_dir = ROOT / ".test_tmp"
    tmp_dir.mkdir(exist_ok=True)

    # ---------------------------------------------------------------------
    # 1️⃣  Ground truth via deterministic plan
    # ---------------------------------------------------------------------
    correct_answer = compute_correct_answer(tmp_dir)

    # ---------------------------------------------------------------------
    # 2️⃣  Agent answer (offline deterministic path)
    # ---------------------------------------------------------------------
    agent_answer = run_agent(tmp_dir)

    # ---------------------------------------------------------------------
    # 3️⃣  Pass/fail evaluation
    # ---------------------------------------------------------------------
    passed = int(correct_answer.strip() == agent_answer.strip())

    Path(args.output).write_text(str(passed))
    print(f"Test result written to {args.output}: {passed}")


if __name__ == "__main__":
    main()
