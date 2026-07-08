import argparse
import importlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

"""A lightweight test-harness that compares the agent’s answer with the
canonical solution.

Fixes over the buggy previous version:
1. --output is now OPTIONAL (defaults to stdout if omitted).
2. os is imported at module level so helper functions can access it.
3. Temporary files are properly closed before being passed to subprocesses
   (important on Windows).
4. Simplified normalise() to handle common whitespace / capitalisation issues.
"""

# ---------------------------------------------------------------------------
# Helpers for DB & reference answer
# ---------------------------------------------------------------------------

def ensure_database_exists() -> None:
    """Generate the augmented synthetic database if it is missing."""
    db_path = Path("synthetic_finance.db")
    if db_path.exists():
        return  # already there

    gen = importlib.import_module("synthetic_db_generator_augmented")
    gen.build_database(str(db_path))


def compute_expected_answer() -> str:
    """Run the canonical plan to obtain the ground-truth answer."""
    from correct_plan_augmented import main as correct_main

    with tempfile.NamedTemporaryFile("w+", delete=False) as tmp:
        tmp_path = tmp.name
    correct_main(tmp_path)
    expected = Path(tmp_path).read_text().strip()
    Path(tmp_path).unlink(missing_ok=True)
    return expected

# ---------------------------------------------------------------------------
# Agent runner
# ---------------------------------------------------------------------------

def run_agent(system_prompt: Path, model_name: str, api_key: str | None, api_base: str | None) -> str:
    """Invoke agent.py via subprocess and capture its answer."""

    with tempfile.NamedTemporaryFile("w+", delete=False) as out_file,
         tempfile.NamedTemporaryFile("w+", delete=False) as verbose_file:
        pass  # just to create & close them – paths needed below

    cmd: list[str] = [
        sys.executable,
        "agent.py",
        "--system_prompt_file",
        str(system_prompt),
        "--output",
        out_file.name,
        "--output_verbose",
        verbose_file.name,
        "--model_name",
        model_name,
    ]
    if api_key:
        cmd.extend(["--api_key", api_key])
    if api_base:
        cmd.extend(["--api_base", api_base])

    # Ensure the API key is visible to lower layers as env-var fallback
    env = os.environ.copy()
    if api_key:
        env["OPENAI_API_KEY"] = api_key

    try:
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
    except subprocess.CalledProcessError:
        return "__agent_failed__"

    answer = Path(out_file.name).read_text().strip()

    # Cleanup temp files
    for fp in (out_file.name, verbose_file.name):
        try:
            Path(fp).unlink(missing_ok=True)
        except Exception:
            pass

    return answer

# ---------------------------------------------------------------------------
# Utility
# ---------------------------------------------------------------------------

def normalise(text: str) -> str:
    """Lower-case and collapse surrounding whitespace for rudimentary compare."""
    return " ".join(text.strip().lower().split())

# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run agent and compare output to ground truth.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    parser.add_argument("--output", default=None, help="Optional file to write 1/0 (pass/fail). Defaults to stdout.")
    args = parser.parse_args()

    ensure_database_exists()
    expected = compute_expected_answer()

    prompt_path = Path("agent_system_prompt.txt")
    if not prompt_path.exists():
        raise FileNotFoundError("agent_system_prompt.txt not found; cannot test agent.")

    agent_answer = run_agent(prompt_path, args.model_name, args.api_key, args.api_base)

    passed = normalise(agent_answer) == normalise(expected)
    result_text = "1" if passed else "0"

    if args.output:
        Path(args.output).write_text(result_text)
    else:
        print(result_text)


if __name__ == "__main__":
    main()
