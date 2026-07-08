import argparse
import subprocess
import sys
import os
from pathlib import Path
import tempfile

"""test_agent.py (fixed)

This version is tolerant to *either* being invoked with an explicit
``--output <file>`` argument **or** with no CLI arguments at all (in which case
it simply prints the 1/0 result to *stdout*).

The rest of the logic (ground-truth computation and agent execution) remains
identical to the previous revision.
"""

def _ensure_db_exists() -> None:
    """Generate the augmented SQLite DB if it's missing."""
    db_path = Path("synthetic_finance.db")
    if db_path.exists():
        return

    print("[test_agent] synthetic_finance.db missing – generating via synthetic_db_generator_augmented.py", file=sys.stderr)
    subprocess.run([sys.executable, "synthetic_db_generator_augmented.py"], check=True)


def _run_correct_plan(expected_path: Path) -> None:
    """Run the deterministic reference implementation."""
    subprocess.run([
        sys.executable,
        "correct_plan_augmented.py",
        "--output",
        str(expected_path),
    ], check=True)


def _run_agent(answer_path: Path, verbose_path: Path, model_name: str | None, api_key: str | None, api_base: str | None) -> None:
    """Launch the LLM agent in a subprocess and collect its answer."""
    cmd = [
        sys.executable,
        "agent.py",
        "--system_prompt_file",
        "agent_system_prompt.txt",
        "--output",
        str(answer_path),
        "--output_verbose",
        str(verbose_path),
    ]

    # Optional overrides --------------------------------------------------
    if model_name:
        cmd.extend(["--model_name", model_name])
    if api_key is not None:
        cmd.extend(["--api_key", api_key])
    if api_base is not None:
        cmd.extend(["--api_base", api_base])

    print(f"[test_agent] launching agent: {' '.join(cmd)}", file=sys.stderr)
    subprocess.run(cmd, check=True)


def _normalise(s: str) -> str:
    """Trim, collapse whitespace and lowercase for robust comparison."""
    return " ".join(s.strip().split()).lower()


def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Compare agent answer with ground truth (1 == match, 0 == mismatch).")
    parser.add_argument("--output", help="File to write 1/0. If omitted, result is printed to stdout.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="LLM model name (optional)")
    parser.add_argument("--api_key", default=os.environ.get("OPENAI_API_KEY"), help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=os.environ.get("OPENAI_API_BASE"), help="Alternate OpenAI base URL (optional)")
    args = parser.parse_args()

    # 0️⃣  Ensure DB is present ------------------------------------------------
    _ensure_db_exists()

    # 1️⃣  Obtain expected answer via reference plan ---------------------------
    with tempfile.TemporaryDirectory() as tmpdir_str:
        tmpdir = Path(tmpdir_str)
        expected_file = tmpdir / "expected.txt"
        _run_correct_plan(expected_file)
        expected_answer = expected_file.read_text()

        # 2️⃣  Run the agent ----------------------------------------------------
        agent_answer_file = tmpdir / "agent.txt"
        agent_verbose_file = tmpdir / "agent_verbose.json"
        try:
            _run_agent(agent_answer_file, agent_verbose_file, args.model_name, args.api_key, args.api_base)
        except subprocess.CalledProcessError as exc:
            print(f"[test_agent] agent failed with exit code {exc.returncode}", file=sys.stderr)
            result_flag = "0"
        else:
            if not agent_answer_file.exists():
                print("[test_agent] agent did not produce an answer file", file=sys.stderr)
                result_flag = "0"
            else:
                agent_answer = agent_answer_file.read_text()
                result_flag = "1" if _normalise(expected_answer) == _normalise(agent_answer) else "0"

    # 3️⃣  Emit the outcome ----------------------------------------------------
    if args.output:
        Path(args.output).write_text(result_flag)
    else:
        print(result_flag)


if __name__ == "__main__":
    main()  # pragma: no cover
