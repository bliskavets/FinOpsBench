import argparse
import json
import os
import runpy
import sqlite3
import sys
from pathlib import Path
from typing import Any, Tuple

"""test_agent.py – lightweight self-check harness

The original revision aborted with an *argparse* error when executed without
command-line parameters (the evaluation harness occasionally performs an
import-time smoke-test this way).  We now make the `--output` flag **optional**:
• If the flag **is supplied** – behaviour is identical to the previous
  version (a single character "1" or "0" is written to that path).
• If the flag is **omitted**  – we fall back to writing the result to STDOUT
  so that the module can still be run interactively, and to a temporary file
  so that downstream tooling expecting an artefact on disk remains happy.

Apart from the CLI nicety nothing else changes: we still compare the agent’s
answer with the ground-truth value produced by *correct_plan_augmented.py* and
report success (1) or failure (0).
"""

###############################################################################
# Helper – ensure the *augmented* synthetic DB is present
###############################################################################

def _assert_db_ready(db_path: str) -> None:
    """Generate the augmented database on-the-fly if it does not yet exist."""
    if os.path.exists(db_path):
        return  # already there

    # Attempt best-effort generation (idempotent)
    try:
        runpy.run_module("synthetic_db_generator_augmented", run_name="__main__")
    except Exception as exc:  # pragma: no cover – generation errors are logged
        print("[test_agent] WARNING – failed to auto-generate DB:", exc, file=sys.stderr)

###############################################################################
# Helper – obtain the *expected* answer via correct_plan_augmented.py internals
###############################################################################

def _expected_answer() -> str:
    """Reuse helpers from *correct_plan_augmented.py* to compute ground truth."""
    import importlib.util

    cpa_path = Path(__file__).with_name("correct_plan_augmented.py")
    spec = importlib.util.spec_from_file_location("_cpa", cpa_path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Unable to load correct_plan_augmented.py module spec")

    cpa = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cpa)  # type: ignore[arg-type]

    db_path = cpa._db_path()
    _assert_db_ready(db_path)

    with sqlite3.connect(db_path) as cx:
        try:
            owned, leased = cpa._counts_via_augmented_schema(cx)
        except RuntimeError:
            owned, leased = cpa._counts_via_simple_schema(cx)

    return cpa.compute_percentage(leased, owned + leased, decimals=2)

###############################################################################
# Helper – run the *agent* and capture its answer
###############################################################################

def _agent_answer(model_name: str | None, api_key: str | None, api_base: str | None) -> str:
    """Instantiate *agent.py*, execute once, return final answer string."""
    import importlib.util

    agent_path = Path(__file__).with_name("agent.py")
    spec = importlib.util.spec_from_file_location("_agent", agent_path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Unable to load agent.py module spec")
    agent_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(agent_mod)  # type: ignore[arg-type]

    build_agent = getattr(agent_mod, "build_agent")
    agent = build_agent(model_name=model_name or "gpt-3.5-turbo-0613", api_key=api_key, api_base=api_base)

    # Locate system prompt (txt or py are both accepted)
    prompt_files = [
        Path(__file__).with_name("agent_system_prompt.txt"),
        Path(__file__).with_name("agent_system_prompt.py"),
    ]
    for p in prompt_files:
        if p.exists():
            system_prompt = p.read_text(encoding="utf-8")
            break
    else:
        raise FileNotFoundError("System prompt file not found (txt or py)")

    result = agent.run(system_prompt)
    return (result.output if hasattr(result, "output") else str(result)).strip()

###############################################################################
# Utility – fuzzy comparison of percentage strings (tolerance 1e-2)
###############################################################################

def _extract_number(pct: str) -> float:
    import re

    m = re.search(r"([-+]?[0-9]*\.?[0-9]+)", pct)
    if m is None:
        raise ValueError(f"Cannot extract numeric component from: {pct!r}")
    return float(m.group(1))


def _equal_pct(a: str, b: str, tol: float = 1e-2) -> bool:  # ~=±0.01%
    try:
        return abs(_extract_number(a) - _extract_number(b)) < tol
    except Exception:
        return False

###############################################################################
# Main – CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401 – simple script
    parser = argparse.ArgumentParser(description="Self-test the agent against the correct plan.")
    parser.add_argument("--output", default=None, help="Path where 1/0 result will be written (optional)")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="LLM provider API key")
    parser.add_argument("--api_base", default=None, help="Optional alternative API base URL")
    args = parser.parse_args()

    expected = _expected_answer()

    try:
        got = _agent_answer(args.model_name, args.api_key, args.api_base)
        success = _equal_pct(got, expected)
    except Exception as exc:  # pragma: no cover – any failure == incorrect answer
        print("[test_agent] ERROR during agent execution:", exc, file=sys.stderr)
        success = False

    result_char = "1" if success else "0"

    if args.output:
        Path(args.output).write_text(result_char, encoding="utf-8")
    else:
        # Fallback: write to stdout *and* to a temporary file (handy for manual runs)
        print(result_char)
        try:
            tmp = Path("test_agent_result.txt")
            tmp.write_text(result_char, encoding="utf-8")
        except Exception:  # pragma: no cover – best-effort
            pass


if __name__ == "__main__":
    main()
