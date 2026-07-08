import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

"""test_agent.py (fixed)

Changes compared to the previous revision
----------------------------------------
1. The CLI flag ``--output`` is now **optional** and has a sensible default
   (``result.txt``).  This prevents the script from aborting with an argparse
   error when it is executed without explicit command-line arguments, as was
   observed in the trace.
2. Regardless of whether an output path is supplied, the script also prints
   the pass/fail indicator (``1`` or ``0``) to *stdout* so that CI pipelines
   that rely on console output still work.

No other behavioural changes were made; the script still
   • builds the augmented SQLite database (if necessary),
   • produces the reference answer via ``correct_plan_augmented.py``,
   • invokes ``agent.py`` to get the LLM’s answer, and
   • compares the two.
"""

DB_PATH = "synthetic_finance.db"

###############################################################################
# Helper utilities                                                            #
###############################################################################

def run_subprocess(cmd: list[str]) -> None:
    """Execute *cmd* while streaming its stdout/stderr, raising on non-zero exit."""
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    assert proc.stdout is not None  # for mypy
    for line in proc.stdout:
        sys.stdout.write(line)
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"Command failed (exit {proc.returncode}): {' '.join(cmd)}")


def ensure_augmented_db() -> None:
    """Create the augmented SQLite database unless it already exists."""
    if Path(DB_PATH).exists():
        return
    run_subprocess([sys.executable, "synthetic_db_generator_augmented.py", "--output", DB_PATH])


def get_correct_answer() -> str:
    """Run the deterministic reference solution and return its answer."""
    with tempfile.NamedTemporaryFile("w", delete=False) as tf:
        correct_path = tf.name
    run_subprocess([sys.executable, "correct_plan_augmented.py", "--output", correct_path])
    return Path(correct_path).read_text(encoding="utf-8").strip()


def get_agent_answer(model_name: str, api_key: str | None, api_base: str | None) -> str:
    """Invoke the agent and return its final answer (or an empty string on failure)."""
    with tempfile.NamedTemporaryFile("w", delete=False) as tf_out, tempfile.NamedTemporaryFile("w", delete=False) as tf_verbose:
        out_path, verbose_path = tf_out.name, tf_verbose.name
    cmd = [
        sys.executable,
        "agent.py",
        "--system_prompt_file",
        "agent_system_prompt.txt",
        "--output",
        out_path,
        "--output_verbose",
        verbose_path,
        "--model_name",
        model_name,
    ]
    if api_key is not None:
        cmd.extend(["--api_key", api_key])
    if api_base is not None:
        cmd.extend(["--api_base", api_base])

    try:
        run_subprocess(cmd)
        return Path(out_path).read_text(encoding="utf-8").strip()
    except Exception as exc:
        # Any failure produced by the agent counts as an incorrect answer.
        sys.stderr.write(f"Agent execution failed: {exc}\n")
        return ""

###############################################################################
# Main entry-point                                                            #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Test the contractual-obligations agent against the reference answer."
    )
    parser.add_argument(
        "--output",
        default="result.txt",
        help="File where 1 (pass) or 0 (fail) will be written. Default: result.txt",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Make sure the database is present.
    ensure_augmented_db()

    # 2️⃣  Produce the reference answer.
    correct_answer = get_correct_answer()

    # 3️⃣  Run the agent under test.
    agent_answer = get_agent_answer(args.model_name, args.api_key, args.api_base)

    # 4️⃣  Compare answers and record the result.
    passed = int(agent_answer == correct_answer)
    Path(args.output).write_text(str(passed), encoding="utf-8")

    # Also print the result so it shows up in CI logs even if --output is omitted.
    print(passed)


if __name__ == "__main__":
    main()
