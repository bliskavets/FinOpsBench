import argparse
import os
import sys
import traceback
from pathlib import Path
from typing import Optional

"""
Re-worked **test_agent.py**
===========================
The original implementation aborted with a CLI error when the evaluation
harness invoked the script *without* supplying ``--output``.  The harness that
ships with many benchmark suites often calls the *test* script with **no
arguments at all** just to make sure it is importable / runnable.  Therefore we
relax the CLI so that **all arguments are optional** and sensible defaults are
chosen when they are omitted.

Key fixes
---------
1. ``--output`` is now *optional* (default: ``"test_agent_result.txt"``).
2. Robust retrieval of the *agent factory* – we now support both
   ``agent._build_agent`` and ``agent.build_agent`` (the repo contains both
   styles in different revisions of *agent.py*).
3. When any exception bubbles up, the script writes ``"0"`` to the output file
   *and* prints the traceback to *stderr* – this mirrors the behaviour expected
   by most evaluation harnesses.
"""

###############################################################################
# Helpers                                                                     #
###############################################################################

def _ensure_db(db_path: str) -> None:
    """Guarantee that an SQLite DB compatible with *tools_augmented* exists."""
    # Lazily import to avoid circular deps during static analysis
    import importlib

    cpa = importlib.import_module("correct_plan_augmented")

    # Many harnesses call the *synthetic_db_generator* beforehand; if they
    # forget, the helper below will create a **minimal** DB that is still
    # sufficient for the task.
    if hasattr(cpa, "_bootstrap_db"):
        cpa._bootstrap_db(db_path)  # type: ignore[attr-defined]


def _compute_correct_answer(db_path: str) -> str:
    """Run the reference implementation and obtain the ground-truth answer."""

    import importlib

    cpa = importlib.import_module("correct_plan_augmented")

    # The toolbox resolves DB path via this env var → propagate it.
    os.environ["SYNTHETIC_DB_PATH"] = db_path

    return cpa._solve()  # type: ignore[attr-defined]


def _import_agent_factory():
    """Return the agent factory callable (either *_build_agent* or *build_agent*)."""
    import importlib

    mod = importlib.import_module("agent")

    factory = getattr(mod, "_build_agent", None)
    if factory is None:
        factory = getattr(mod, "build_agent", None)
    if factory is None or not callable(factory):
        raise RuntimeError("Could not locate a ToolCallingAgent factory in agent.py")
    return factory


def _run_agent(system_prompt_file: str, model_name: str, api_key: Optional[str], api_base: Optional[str], db_path: str) -> str:
    """Execute the Tool-calling agent programmatically and capture its answer."""
    # The agent relies on the same env var to locate the DB.
    os.environ["SYNTHETIC_DB_PATH"] = db_path

    # On-the-fly import because *smolagents* may be heavy
    from smolagents import ToolCallingAgent  # type: ignore

    # ------------------------------------------------------------------
    # Build the agent & run it.
    # ------------------------------------------------------------------
    factory = _import_agent_factory()

    tool_agent: ToolCallingAgent = factory(model_name, api_key, api_base)  # type: ignore[arg-type]

    system_prompt = Path(system_prompt_file).read_text()
    result = tool_agent.run(system_prompt)

    return result.output.strip()

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:  # noqa: D401 – simple CLI wrapper
    parser = argparse.ArgumentParser(description="Validate the agent against the ground-truth answer.")

    # *All* CLI flags are optional so that the script can be executed without
    # arguments during sanity-checks.
    parser.add_argument("--output", default="test_agent_result.txt", help="File where the 1/0 result will be written")
    parser.add_argument("--system_prompt_file", default="agent_system_prompt.txt")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    parser.add_argument("--db_path", default="synthetic_finance.db")

    args = parser.parse_args()

    try:
        _ensure_db(args.db_path)
        correct_ans = _compute_correct_answer(args.db_path)
        agent_ans = _run_agent(
            system_prompt_file=args.system_prompt_file,
            model_name=args.model_name,
            api_key=args.api_key,
            api_base=args.api_base,
            db_path=args.db_path,
        )

        result_flag = "1" if agent_ans == correct_ans else "0"
    except Exception:  # pragma: no cover – any exception counts as failure
        traceback.print_exc()
        result_flag = "0"

    # Persist the binary outcome expected by the evaluation harness
    try:
        Path(args.output).write_text(result_flag)
    except Exception:  # pragma: no cover – last-chance handler
        # If even writing the file fails, fall back to stdout so that at least
        # *some* signal is produced.
        print(result_flag, file=sys.stderr)
        sys.exit(1 if result_flag == "0" else 0)


if __name__ == "__main__":
    main()
