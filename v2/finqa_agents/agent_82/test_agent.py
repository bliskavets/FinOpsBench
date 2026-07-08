import argparse
import subprocess
import sys
import tempfile
from pathlib import Path
import os


###############################################################################
# Helper – make sure the augmented SQLite DB exists BEFORE anything else runs
###############################################################################

def _ensure_db_exists(db_path: str = "synthetic_finance.db") -> None:
    """Generate the augmented synthetic DB if it is missing on disk."""
    if Path(db_path).exists():
        return  # Already present – nothing to do

    # Lazy-import to avoid unnecessary overhead when DB exists.
    import synthetic_db_generator_augmented as gen  # type: ignore

    gen.create_augmented_db(db_path)


###############################################################################
# Main driver – executes the agent, runs the reference plan and compares both
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Run agent.py, compare its answer against correct_plan_augmented.py "
            "and output 1 (match) or 0 (mismatch)."
        )
    )

    # The evaluation harness is only *guaranteed* to provide --output.  All
    # other CLI parameters are therefore optional and carry sensible defaults.
    parser.add_argument(
        "--output", required=True, help="File where the 1/0 result will be written."
    )
    parser.add_argument(
        "--system_prompt_file",
        default="agent_system_prompt.txt",
        help="Path to the system-prompt text file (default: agent_system_prompt.txt).",
    )
    parser.add_argument(
        "--output_verbose",
        default="agent_verbose_trace.json",
        help="Where the agent's verbose JSON reasoning trace will be stored.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier.")
    parser.add_argument("--api_key", default=None, help="Provider API key (if required).")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL.")
    args = parser.parse_args()

    # -----------------------------------------------------------------------
    # 1️⃣  Guarantee database presence so BOTH agent and reference plan see it
    # -----------------------------------------------------------------------
    _ensure_db_exists()

    # -----------------------------------------------------------------------
    # 2️⃣  Execute agent.py in a temporary directory to capture its answer
    # -----------------------------------------------------------------------
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_dir_path = Path(tmp_dir)
        agent_answer_path = tmp_dir_path / "agent_answer.txt"
        agent_verbose_path = Path(args.output_verbose)  # may live outside tmp

        agent_cmd = [
            sys.executable,
            "agent.py",
            "--system_prompt_file",
            args.system_prompt_file,
            "--output",
            str(agent_answer_path),
            "--output_verbose",
            str(agent_verbose_path),
            "--model_name",
            args.model_name,
        ]
        if args.api_key is not None:
            agent_cmd.extend(["--api_key", args.api_key])
        if args.api_base is not None:
            agent_cmd.extend(["--api_base", args.api_base])

        subprocess.run(agent_cmd, check=True)

        # -------------------------------------------------------------------
        # 3️⃣  Compute ground-truth answer via correct_plan_augmented.py
        # -------------------------------------------------------------------
        correct_answer_path = tmp_dir_path / "correct_answer.txt"
        subprocess.run(
            [sys.executable, "correct_plan_augmented.py", "--output", str(correct_answer_path)],
            check=True,
        )

        # -------------------------------------------------------------------
        # 4️⃣  Compare answers – strict string equality after .strip()
        # -------------------------------------------------------------------
        agent_answer = agent_answer_path.read_text().strip()
        correct_answer = correct_answer_path.read_text().strip()

        result = "1" if agent_answer == correct_answer else "0"
        Path(args.output).write_text(result)

        # Verbose trace already at desired location (agent_verbose_path)


if __name__ == "__main__":
    main()