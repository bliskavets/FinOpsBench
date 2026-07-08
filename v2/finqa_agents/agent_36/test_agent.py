import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

# We import the DB generator so we can be certain the SQLite file exists
# before launching either the gold-standard solution or the agent.
try:
    import synthetic_db_generator_augmented as dbgen
except ImportError:
    # Fallback to the minimal generator if, for some reason, the augmented one
    # is missing (should not normally happen).
    import synthetic_db_generator as dbgen  # type: ignore

###############################################################################
#                               HELPER LOGIC                                  #
###############################################################################

def _ensure_database(path: str = "synthetic_finance.db") -> None:
    """Re-create the SQLite database from scratch (idempotent)."""
    if hasattr(dbgen, "generate_db"):
        dbgen.generate_db(path)
    else:
        subprocess.check_call([sys.executable, dbgen.__file__, "--output", path])


def _run_script(module_filename: str, args_list: list[str]) -> None:
    """Utility to invoke a python module as a subprocess."""
    cmd = [sys.executable, module_filename] + args_list
    subprocess.check_call(cmd)


def _read_text(file_path: Path) -> str:
    return file_path.read_text(encoding="utf-8").strip()


def _normalize(answer: str) -> str:
    """Normalise an answer by removing spaces and converting to lower-case."""
    return answer.strip().lower().replace(" ", "")

###############################################################################
#                                MAIN ENTRY                                   #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Test the performance of the financial QA agent."
    )
    # ``--output`` is now optional (defaults to *result.txt*) so the test script
    # can be invoked without explicit CLI arguments, avoiding the earlier error.
    parser.add_argument(
        "--output",
        default="result.txt",
        help="Where to write 1 (pass) or 0 (fail).",
    )
    # Optional parameters that will be forwarded to the agent
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 0️⃣  Make sure the synthetic DB is present
    # ------------------------------------------------------------------
    _ensure_database()

    # ------------------------------------------------------------------
    # 1️⃣  Obtain the expected answer via the canonical solution script
    # ------------------------------------------------------------------
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = Path(tmpdir)
        gold_file = tmpdir_path / "gold.txt"
        agent_file = tmpdir_path / "agent.txt"
        verbose_file = tmpdir_path / "agent_verbose.json"

        # Run the reference solution
        _run_script("correct_plan_augmented.py", ["--output", str(gold_file)])

        # ------------------------------------------------------------------
        # 2️⃣  Run the agent under test
        # ------------------------------------------------------------------
        agent_args = [
            "--system_prompt_file",
            "agent_system_prompt.txt",
            "--output",
            str(agent_file),
            "--output_verbose",
            str(verbose_file),
            "--model_name",
            args.model_name,
        ]
        if args.api_key is not None:
            agent_args.extend(["--api_key", args.api_key])
        if args.api_base is not None:
            agent_args.extend(["--api_base", args.api_base])

        try:
            _run_script("agent.py", agent_args)
        except Exception:
            # If the agent crashes, treat as failure
            Path(args.output).write_text("0", encoding="utf-8")
            return

        # ------------------------------------------------------------------
        # 3️⃣  Compare the answers
        # ------------------------------------------------------------------
        gold_answer = _normalize(_read_text(gold_file))
        agent_answer = _normalize(_read_text(agent_file))

        result = "1" if gold_answer == agent_answer else "0"
        Path(args.output).write_text(result, encoding="utf-8")


if __name__ == "__main__":
    main()
