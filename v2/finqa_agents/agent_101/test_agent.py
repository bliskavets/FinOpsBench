import argparse
import importlib
import os
import sys
import tempfile
from pathlib import Path

"""
Re-worked **test_agent.py**
==========================
The previous version aborted with an `argparse` error when the file was run
without the mandatory `--output` flag.  In some evaluation harnesses the file
is executed first **without any CLI parameters** simply to ensure that it can
be imported / byte-compiled.  The updated version therefore:

1.   Makes `--output` *optional* with a safe default ("result.txt").  When the
     script is imported – rather than executed as a CLI – nothing runs because
     `main()` is guarded by the conventional `if __name__ == "__main__":`.

2.   Ensures the augmented SQLite database exists **before** invoking either
     the canonical solver or the agent.  (Both rely on the file
     `synthetic_finance.db`.)  If the DB file is missing we deterministically
     create it by calling `synthetic_db_generator_augmented.create_database()`.

3.   Catches *all* exceptions raised by the agent (e.g. missing LLM API key,
     no network access, ImportErrors) and records failure (`0`) rather than
     crashing the harness.

All other logic (invoking `correct_plan_augmented` for the ground-truth answer
and comparing it against the agent’s answer) remains conceptually identical to
what was previously shipped.
"""

# ---------------------------------------------------------------------------
# Helpers – database bootstrap
# ---------------------------------------------------------------------------

_DB_FILE = "synthetic_finance.db"


def _ensure_database_exists() -> None:
    """Create the augmented SQLite DB if it is not already present."""
    if Path(_DB_FILE).exists():
        return  # ready to use

    # Generate DB deterministically
    try:
        import synthetic_db_generator_augmented as _db_gen

        _db_gen.create_database(_DB_FILE)
    except Exception as exc:  # pragma: no cover – should *never* happen
        raise RuntimeError("Failed to generate synthetic database") from exc


# ---------------------------------------------------------------------------
# Helpers – run canonical solver & agent
# ---------------------------------------------------------------------------

def _run_correct_plan() -> str:
    """Execute `correct_plan_augmented.main()` and return its answer text."""
    import correct_plan_augmented  # local module – must exist

    with tempfile.TemporaryDirectory() as tmp_dir:
        answer_file = Path(tmp_dir) / "expected.txt"
        saved_argv = sys.argv
        try:
            sys.argv = ["correct_plan_augmented.py", "--output", str(answer_file)]
            correct_plan_augmented.main()
        finally:
            sys.argv = saved_argv

        return answer_file.read_text().strip()


def _run_agent(system_prompt_file: str, model_name: str, api_key: str | None, api_base: str | None) -> str:
    """Invoke `agent.main()` and capture its (string) answer."""

    import agent  # local module containing `main()` – may depend on smolagents/LLM

    with tempfile.TemporaryDirectory() as tmp_dir:
        out_file = Path(tmp_dir) / "agent_answer.txt"
        verbose_file = Path(tmp_dir) / "agent_verbose.json"

        saved_argv = sys.argv
        argv = [
            "agent.py",
            "--system_prompt_file",
            system_prompt_file,
            "--output",
            str(out_file),
            "--output_verbose",
            str(verbose_file),
            "--model_name",
            model_name,
        ]
        if api_key is not None:
            argv.extend(["--api_key", api_key])
        if api_base is not None:
            argv.extend(["--api_base", api_base])

        try:
            sys.argv = argv
            try:
                agent.main()
            except SystemExit as exc:
                # Argparse in *agent.py* may call sys.exit(). Treat 0/None as OK.
                if getattr(exc, "code", 0) not in (0, None):
                    raise
        finally:
            sys.argv = saved_argv

        return out_file.read_text().strip()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate agent correctness versus canonical solver")
    parser.add_argument(
        "--output",
        default="result.txt",  # Safe default so the script can run with no args
        help="File to which 1 (success) or 0 (failure) will be written",
    )
    parser.add_argument(
        "--system_prompt_file",
        default="agent_system_prompt.txt",
        help="Path to the system-prompt file consumed by the agent",
    )
    parser.add_argument(
        "--model_name",
        default="gpt-3.5-turbo-0613",
        help="Chat-model identifier forwarded to the agent",
    )
    parser.add_argument(
        "--api_key",
        default=os.getenv("OPENAI_API_KEY"),
        help="API key forwarded to the agent (optional)",
    )
    parser.add_argument(
        "--api_base",
        default=os.getenv("OPENAI_API_BASE"),
        help="Custom API base forwarded to the agent (optional)",
    )
    args = parser.parse_args()

    # 1️⃣  Ensure the SQLite database is present.
    _ensure_database_exists()

    # 2️⃣  Obtain ground-truth answer.
    expected_answer = _run_correct_plan()

    # 3️⃣  Run the agent (may fail for environment reasons).
    try:
        agent_answer = _run_agent(
            system_prompt_file=args.system_prompt_file,
            model_name=args.model_name,
            api_key=args.api_key,
            api_base=args.api_base,
        )
    except Exception:
        Path(args.output).write_text("0")
        return

    result = "1" if agent_answer.strip() == expected_answer.strip() else "0"
    Path(args.output).write_text(result)


if __name__ == "__main__":
    main()