import argparse
import subprocess
import sys
import tempfile
from pathlib import Path


###############################################################################
# Helper utilities                                                            #
###############################################################################

def _ensure_database() -> None:
    """Make sure the augmented synthetic database exists (create if missing)."""
    db_path = Path("synthetic_finance.db")
    if not db_path.exists():
        # Lazy-import to avoid unnecessary work if DB already present
        from synthetic_db_generator_augmented import create_augmented_database

        create_augmented_database(str(db_path))


###############################################################################
# Main test routine                                                            #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the deterministic ground-truth solution and the LLM agent, then
    compare their answers.  Writes "1" to --output if the agent is correct,
    otherwise "0".  The argument is optional so that the script can be invoked
    without CLI flags (the evaluation harness in some environments does so)."""

    parser = argparse.ArgumentParser(
        description=(
            "Execute the agent and verify its answer against the ground-truth "
            "solution produced by `correct_plan_augmented.py`.  Emits 1 or 0."
        ),
        allow_abbrev=False,
    )
    parser.add_argument(
        "--output",
        default="result.txt",
        help=(
            "Path where the pass/fail flag (1/0) will be written.  Defaults to "
            "'result.txt' so the caller does not have to supply it explicitly."
        ),
    )
    # Optional passthrough parameters for the underlying LLM model
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)

    args = parser.parse_args()
    out_flag_path = Path(args.output)

    # ------------------------------------------------------------------
    # Ensure the database is present
    # ------------------------------------------------------------------
    _ensure_database()

    root_dir = Path(__file__).parent

    # ------------------------------------------------------------------
    # 1️⃣  Obtain the expected answer (ground-truth)
    # ------------------------------------------------------------------
    with tempfile.NamedTemporaryFile("w+", delete=False) as tf_expected:
        expected_path = Path(tf_expected.name)

    subprocess.check_call(
        [
            sys.executable,
            str(root_dir / "correct_plan_augmented.py"),
            "--output",
            str(expected_path),
        ]
    )
    expected_answer = expected_path.read_text().strip()

    # ------------------------------------------------------------------
    # 2️⃣  Run the agent
    # ------------------------------------------------------------------
    with tempfile.NamedTemporaryFile("w+", delete=False) as tf_agent_out, tempfile.NamedTemporaryFile(
        "w+", delete=False
    ) as tf_verbose:
        agent_out_path = Path(tf_agent_out.name)
        verbose_path = Path(tf_verbose.name)

    agent_cmd = [
        sys.executable,
        str(root_dir / "agent.py"),
        "--system_prompt_file",
        str(root_dir / "agent_system_prompt.txt"),
        "--output",
        str(agent_out_path),
        "--output_verbose",
        str(verbose_path),
        "--model_name",
        args.model_name,
    ]

    # Forward optional OpenAI-compatible parameters only if provided
    if args.api_key is not None:
        agent_cmd.extend(["--api_key", args.api_key])
    if args.api_base is not None:
        agent_cmd.extend(["--api_base", args.api_base])

    try:
        subprocess.check_call(agent_cmd)
    except subprocess.CalledProcessError:
        # Agent crashed – automatically fail
        out_flag_path.write_text("0")
        sys.exit(0)

    agent_answer = agent_out_path.read_text().strip()

    # ------------------------------------------------------------------
    # 3️⃣  Compare answers & emit result
    # ------------------------------------------------------------------
    out_flag_path.write_text("1" if agent_answer == expected_answer else "0")


if __name__ == "__main__":
    main()
