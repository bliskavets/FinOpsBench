import argparse
import sys
import tempfile
from importlib import import_module
from pathlib import Path
from typing import Optional

# -----------------------------------------------------------------------------
# Ground-truth solver (deterministic) – we compare the agent’s answer to this.
# -----------------------------------------------------------------------------
from correct_plan_augmented import main as solve_ground_truth  # type: ignore

# -----------------------------------------------------------------------------
# Ensure that the *augmented* synthetic database exists before we do anything.
# -----------------------------------------------------------------------------
try:
    from synthetic_db_generator_augmented import generate_database as _ensure_db  # type: ignore
except ImportError as exc:  # pragma: no cover
    sys.stderr.write("FATAL: synthetic_db_generator_augmented.py missing – cannot run tests.\n")
    raise SystemExit(1) from exc

DB_PATH = "synthetic_finance.db"


def ensure_database() -> None:
    """Create the augmented DB **iff** it is not already present on disk."""
    if not Path(DB_PATH).exists():
        _ensure_db(DB_PATH)


# -----------------------------------------------------------------------------
# Helper to execute `agent.py` *inline* (avoids spawning a new Python process).
# -----------------------------------------------------------------------------

def run_agent(
    system_prompt_file: str,
    model_name: Optional[str] = None,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> str:
    """Load `agent.py` as a module, execute its CLI entry-point and capture output."""

    # Import the agent module dynamically (so that we can call it in-process).
    agent_mod = import_module("agent")

    # Run the module as `__main__` so that its CLI arg-parsing branch executes.
    import runpy
    with tempfile.TemporaryDirectory() as tmpdir:
        out_file = Path(tmpdir) / "agent_answer.txt"
        verbose_file = Path(tmpdir) / "agent_verbose.json"

        # Simulate command-line argv expected by agent.py
        argv_backup = sys.argv.copy()
        sys.argv = [
            "agent.py",
            "--system_prompt_file",
            system_prompt_file,
            "--output",
            str(out_file),
            "--output_verbose",
            str(verbose_file),
        ]
        if model_name:
            sys.argv.extend(["--model_name", model_name])
        if api_key:
            sys.argv.extend(["--api_key", api_key])
        if api_base:
            sys.argv.extend(["--api_base", api_base])

        try:
            runpy.run_module(agent_mod.__name__, run_name="__main__")
        finally:
            sys.argv = argv_backup

        return out_file.read_text().strip()


# -----------------------------------------------------------------------------
# Main routine – compare the agent’s answer with ground truth and emit 1 / 0.
# -----------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple script interface
    parser = argparse.ArgumentParser(
        description="Verify that the LLM agent arrives at the correct answer.",
    )
    parser.add_argument(
        "--system_prompt_file",
        default="agent_system_prompt.txt",
        help="Path to the system prompt fed into the agent (default: agent_system_prompt.txt)",
    )
    parser.add_argument(
        "--model_name",
        default=None,
        help="Optional model name override forwarded to agent.py",
    )
    parser.add_argument("--api_key", default=None, help="Optional API key for LLM provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    parser.add_argument(
        "--output",
        default="test_result.txt",
        help="File to write binary result (1 = pass, 0 = fail). Default: test_result.txt",
    )
    args = parser.parse_args()

    # 1️⃣  Make sure the database is on disk
    ensure_database()

    # 2️⃣  Compute the expected *correct* answer deterministically
    correct_answer = solve_ground_truth().strip()

    # 3️⃣  Run the agent
    try:
        agent_answer = run_agent(
            system_prompt_file=args.system_prompt_file,
            model_name=args.model_name,
            api_key=args.api_key,
            api_base=args.api_base,
        )
    except Exception:  # pragma: no cover – any failure counts as incorrect
        Path(args.output).write_text("0")
        raise SystemExit(0)

    # 4️⃣  Compare answers and persist 1 / 0
    result = "1" if agent_answer == correct_answer else "0"
    Path(args.output).write_text(result)


if __name__ == "__main__":
    main()
