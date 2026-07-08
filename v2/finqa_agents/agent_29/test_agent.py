import argparse
import subprocess
import sys
import tempfile
from pathlib import Path
import importlib

"""
Re-worked **test_agent.py**
--------------------------
The original test-harness failed when the evaluation framework invoked it
without explicitly supplying ``--system_prompt_file`` because the CLI
argument was *required*.

This revision makes the following changes:
1. ``--system_prompt_file`` is **optional** and defaults to
   ``agent_system_prompt.txt`` – the canonical file produced during the
   environment build.
2. The rest of the logic (database reset → ground-truth computation → agent
   execution → comparison) is unchanged.

This makes the harness robust to the typical call pattern used by automated
judging systems which usually provide only ``--output``.
"""

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def ensure_database_created() -> None:
    """(Re)create the augmented SQLite database so tests run in a clean state."""
    dbgen = importlib.import_module("synthetic_db_generator_augmented")
    # synthetic_db_generator_augmented exposes create_database(path)
    if hasattr(dbgen, "create_database"):
        dbgen.create_database("synthetic_finance.db")
    else:
        # Fallback to running its CLI if function is missing
        subprocess.run([sys.executable, "synthetic_db_generator_augmented.py"], check=True)


def run_correct_plan() -> str:
    """Execute correct_plan_augmented.main() and return the expected answer."""
    plan = importlib.import_module("correct_plan_augmented")
    if hasattr(plan, "main"):
        return str(plan.main()).strip()
    # Graceful fallback – should rarely be needed.
    with tempfile.NamedTemporaryFile(delete=False) as tmp:
        subprocess.run([sys.executable, "correct_plan_augmented.py", "--output", tmp.name], check=True)
        return Path(tmp.name).read_text().strip()


def run_agent(
    system_prompt_file: str,
    model_name: str | None,
    api_key: str | None,
    api_base: str | None,
) -> str:
    """Invoke agent.py via a subprocess and capture its answer (string)."""
    with tempfile.TemporaryDirectory() as td:
        answer_path = Path(td) / "agent_answer.txt"
        verbose_path = Path(td) / "agent_verbose.json"

        cmd = [
            sys.executable,
            "agent.py",
            "--system_prompt_file",
            system_prompt_file,
            "--output",
            str(answer_path),
            "--output_verbose",
            str(verbose_path),
        ]
        if model_name:
            cmd.extend(["--model_name", model_name])
        if api_key:
            cmd.extend(["--api_key", api_key])
        if api_base:
            cmd.extend(["--api_base", api_base])

        subprocess.run(cmd, check=True)
        return answer_path.read_text(encoding="utf-8").strip()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Validate the agent’s answer against the ground-truth value."""

    parser = argparse.ArgumentParser(description="Validate agent answer against ground truth.")
    parser.add_argument(
        "--system_prompt_file",
        default="agent_system_prompt.txt",
        help="Path to the system-prompt text file (default: agent_system_prompt.txt)",
    )
    parser.add_argument("--model_name", default=None, help="Chat model name (passed to agent)")
    parser.add_argument("--api_key", default=None, help="API key (passed to agent)")
    parser.add_argument("--api_base", default=None, help="API base URL (passed to agent)")
    parser.add_argument(
        "--output",
        required=True,
        help="File where the success flag (1/0) will be written",
    )
    args = parser.parse_args()

    # 1️⃣  Ensure database is pristine.
    ensure_database_created()

    # 2️⃣  Compute expected answer from deterministic plan.
    expected = run_correct_plan()

    # 3️⃣  Execute the agent.
    try:
        obtained = run_agent(
            system_prompt_file=args.system_prompt_file,
            model_name=args.model_name,
            api_key=args.api_key,
            api_base=args.api_base,
        )
    except Exception:  # noqa: BLE001 – any exception ⇒ failure
        Path(args.output).write_text("0", encoding="utf-8")
        sys.exit(0)

    # 4️⃣  Compare numerically, ignoring minor formatting differences.
    result = 0
    try:
        if float(obtained) == float(expected):
            result = 1
    except ValueError:
        # Non-numeric agent answer → automatic failure.
        result = 0

    Path(args.output).write_text(str(result), encoding="utf-8")


if __name__ == "__main__":
    main()
