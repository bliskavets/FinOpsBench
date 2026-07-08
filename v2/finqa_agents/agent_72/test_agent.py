import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

# Ensure the augmented synthetic database is freshly generated *before* anything
# attempts to query it.
import synthetic_db_generator_augmented  # noqa: F401 – side-effect: exposes .main()
import correct_plan_augmented  # noqa: F401 – authoritative oracle implementation

###############################################################################
# Helper utilities                                                            #
###############################################################################

def rebuild_database() -> None:
    """(Re)create the augmented SQLite DB so that the oracle and the agent work
    off exactly the same dataset every test run."""
    synthetic_db_generator_augmented.main()  # always writes to synthetic_finance.db


def compute_oracle_answer() -> str:
    """Leverage *correct_plan_augmented.py* to obtain the ground-truth answer.
    The helper executes the module’s CLI entry-point in-process while capturing
    its output to a temporary file, and finally returns the answer as a string.
    """
    with tempfile.NamedTemporaryFile(delete=False, mode="w+") as tmp:
        tmp_path = Path(tmp.name)

    # correct_plan_augmented is CLI-driven; emulate argv so we can invoke it
    argv_backup = sys.argv[:]
    try:
        sys.argv = ["correct_plan_augmented", "--output", str(tmp_path)]
        correct_plan_augmented.main()
    finally:
        sys.argv = argv_backup

    return tmp_path.read_text().strip()


def run_agent(system_prompt_path: Path, model_name: str, api_key: str, api_base: str) -> str:
    """Spawn *agent.py* as a subprocess, letting it interact with the DB via the
    provided tools.  The agent writes its answer to a temp file, which we read
    back and return.
    """
    agent_script = Path(__file__).parent / "agent.py"

    with tempfile.NamedTemporaryFile(delete=False, mode="w+") as answer_fp, \
         tempfile.NamedTemporaryFile(delete=False, mode="w+") as verbose_fp:
        answer_path = Path(answer_fp.name)
        verbose_path = Path(verbose_fp.name)

    cmd = [
        sys.executable, str(agent_script),
        "--system_prompt_file", str(system_prompt_path),
        "--output", str(answer_path),
        "--output_verbose", str(verbose_path),
        "--model_name", model_name,
    ]
    # Forward optional OpenAI credentials if provided (empty strings are fine)
    if api_key:
        cmd.extend(["--api_key", api_key])
    if api_base:
        cmd.extend(["--api_base", api_base])

    # Suppress the agent's stdout/stderr – we only care about the final answer.
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    return answer_path.read_text().strip()

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:  # noqa: D401
    """Compare the agent’s answer against the oracle and output 1 (match) or 0."""

    parser = argparse.ArgumentParser(description="Validate the agent against the oracle answer")
    parser.add_argument("--output", default="result.txt", help="File where 1/0 flag will be written")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default="")
    parser.add_argument("--api_base", default="")
    args = parser.parse_args()

    # 1️⃣  Build the database so agent & oracle query the same data
    rebuild_database()

    # 2️⃣  Compute ground-truth answer
    golden_answer = compute_oracle_answer()

    # 3️⃣  Invoke agent
    agent_answer = run_agent(
        system_prompt_path=Path(__file__).parent / "agent_system_prompt.txt",
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )

    # 4️⃣  Compare and persist flag
    result_flag = "1" if agent_answer == golden_answer else "0"
    Path(args.output).write_text(result_flag)


if __name__ == "__main__":
    main()
