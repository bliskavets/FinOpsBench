import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

DB_PATH = Path("synthetic_finance.db")

###############################################################################
# Helper functions                                                             #
###############################################################################

def _ensure_database() -> None:
    """Create the augmented synthetic DB if it does not yet exist."""
    if DB_PATH.exists():
        return  # already generated in a previous run

    # Run the augmented DB generator in a separate Python process so that any
    # import-time side-effects remain isolated.
    subprocess.run(
        [
            sys.executable,
            "synthetic_db_generator_augmented.py",
            "--output",
            str(DB_PATH),
        ],
        check=True,
    )


def _run_correct_plan() -> str:
    """Execute correct_plan_augmented.py and return its answer as a string."""
    with tempfile.NamedTemporaryFile(delete=False, mode="w+") as tmp:
        tmp_path = tmp.name
    subprocess.run([
        sys.executable,
        "correct_plan_augmented.py",
        "--output",
        tmp_path,
    ], check=True)
    return Path(tmp_path).read_text(encoding="utf-8").strip()


def _run_agent(system_prompt: str, model_name: str, api_key: str | None, api_base: str | None) -> str:
    """Invoke agent.py with the provided parameters and return its final answer."""
    with tempfile.NamedTemporaryFile(delete=False, mode="w+") as ans_file, tempfile.NamedTemporaryFile(delete=False, mode="w+") as verbose_file:
        ans_path = ans_file.name
        verbose_path = verbose_file.name

    cmd = [
        sys.executable,
        "agent.py",
        "--system_prompt_file",
        system_prompt,
        "--output",
        ans_path,
        "--output_verbose",
        verbose_path,
        "--model_name",
        model_name,
    ]

    if api_key:
        cmd += ["--api_key", api_key]
    if api_base:
        cmd += ["--api_base", api_base]

    subprocess.run(cmd, check=True)
    return Path(ans_path).read_text(encoding="utf-8").strip()


def _to_float(value: str) -> float:
    """Best-effort conversion of a numeric string to float, ignoring commas."""
    try:
        return float(value.replace(",", "").strip())
    except Exception:
        return float("nan")

###############################################################################
# Main CLI                                                                     #
###############################################################################


def main() -> None:  # noqa: D401
    """Compare the agent's answer with the ground-truth and output 1 or 0."""

    parser = argparse.ArgumentParser(description="Test the agent's answer against the ground-truth.")
    parser.add_argument(
        "--output",
        default="test_result.txt",
        help="Path to write 1 (success) or 0 (failure). If omitted, a file named 'test_result.txt' is created in the current directory.",
    )
    parser.add_argument(
        "--system_prompt_file",
        default="agent_system_prompt.txt",
        help="Location of the system prompt text file",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="LLM model name for the agent")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider (optional)")
    parser.add_argument("--api_base", default=None, help="Custom base URL for the LLM provider (optional)")
    args = parser.parse_args()

    # Make sure the database is present.
    _ensure_database()

    # 1️⃣  Ground-truth answer -------------------------------------------------
    expected_answer = _run_correct_plan()

    # 2️⃣  Agent answer --------------------------------------------------------
    agent_answer = _run_agent(
        system_prompt=args.system_prompt_file,
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )

    # 3️⃣  Numerical comparison (0.01 tolerance) ------------------------------
    expected_val = _to_float(expected_answer)
    agent_val = _to_float(agent_answer)
    success = int(abs(expected_val - agent_val) < 1e-2)

    Path(args.output).write_text(str(success), encoding="utf-8")


if __name__ == "__main__":
    main()
