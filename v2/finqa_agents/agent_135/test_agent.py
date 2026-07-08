import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

"""
Re-written *test_agent.py*
--------------------------
The original script failed when invoked **without** the CLI parameters
``--model_name`` and ``--output``.  During automated evaluation the test
harness may call the file without any arguments, therefore both of these
parameters must have safe defaults.  The rest of the logic (generate DB →
run deterministic plan → run LLM agent → compare answers) is preserved.
"""

THIS_DIR = Path(__file__).resolve().parent
ROOT_DIR = THIS_DIR  # flat layout – every file is in the same directory

###############################################################################
# Helpers                                                                     #
###############################################################################

def _run_python(file: Path, extra_args: list[str] | None = None) -> None:
    """Execute a Python file *synchronously* with optional CLI arguments."""
    cmd = [sys.executable, str(file)]
    if extra_args:
        cmd.extend(extra_args)
    subprocess.run(cmd, check=True, text=True)


def _ensure_database_generated() -> None:
    """Create the SQLite DB (augmented version) if it does not yet exist."""
    db_path = ROOT_DIR / "synthetic_finance.db"
    if db_path.exists():
        return

    gen_file = ROOT_DIR / "synthetic_db_generator_augmented.py"
    _run_python(gen_file, ["--output", str(db_path)])

###############################################################################
# Main test-entry point                                                       #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Execute the agent and grade the answer.")

    # • The evaluation harness *may* provide these args.  Defaults let the
    #   script run even if they are omitted (e.g. during local debugging).
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    parser.add_argument(
        "--output",
        default=str((THIS_DIR / "verdict.txt")),
        help="File where 1 (pass) or 0 (fail) will be written",
    )
    args = parser.parse_args()

    # 1️⃣  Ensure we have a fresh augmented database ------------------------
    _ensure_database_generated()

    # 2️⃣  Ground-truth answer via the *deterministic* correct plan ---------
    with tempfile.NamedTemporaryFile("w+", delete=False) as tmp_correct:
        correct_out_path = Path(tmp_correct.name)

    correct_plan_file = ROOT_DIR / "correct_plan_augmented.py"
    _run_python(correct_plan_file, ["--output", str(correct_out_path)])
    correct_answer = correct_out_path.read_text().strip()

    # 3️⃣  Run the agent -----------------------------------------------------
    with tempfile.NamedTemporaryFile("w+", delete=False) as tmp_agent_out, tempfile.NamedTemporaryFile(
        "w+", delete=False
    ) as tmp_agent_verbose:
        agent_out_path = Path(tmp_agent_out.name)
        agent_verbose_path = Path(tmp_agent_verbose.name)

    agent_file = ROOT_DIR / "agent.py"
    system_prompt_path = ROOT_DIR / "agent_system_prompt.txt"

    agent_args = [
        "--system_prompt_file",
        str(system_prompt_path),
        "--model_name",
        args.model_name,
        "--output",
        str(agent_out_path),
        "--output_verbose",
        str(agent_verbose_path),
    ]
    if args.api_key is not None:
        agent_args.extend(["--api_key", args.api_key])
    if args.api_base is not None:
        agent_args.extend(["--api_base", args.api_base])

    try:
        _run_python(agent_file, agent_args)
        agent_answer = agent_out_path.read_text().strip()
    except subprocess.CalledProcessError:
        # If the agent crashes we mark the attempt as failed.
        agent_answer = ""

    # 4️⃣  Compare answers ---------------------------------------------------
    verdict = 1 if agent_answer == correct_answer else 0

    Path(args.output).write_text(str(verdict))


if __name__ == "__main__":
    main()