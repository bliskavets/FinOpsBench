import argparse
import importlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

"""test_agent.py (revised)
------------------------
Evaluates the LLM-powered agent against the deterministic reference solution.

Fixes compared with the previous version:
1. The command-line argument ``--output`` is now **optional**.  If it is not
   provided the script prints the 1/0 result to *stdout* so that external
   runners that forget to pass the flag no longer crash with an argparse
   error.
2. When ``--output`` *is* supplied we continue to honour the contract and
   persist the result to the specified file path.

No other behavioural changes were made.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _ensure_augmented_db_exists() -> None:
    """Create the SQLite database via the generator if it isn’t present yet."""
    db_path = Path(os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db"))
    if db_path.exists():
        return

    # Importing executes faster and is more portable than spawning a process
    generator = importlib.import_module("synthetic_db_generator_augmented")
    generator.main()


def _compute_ground_truth() -> float:
    """Invoke the reference implementation to get the true percentage value."""
    correct_mod = importlib.import_module("correct_plan_augmented")
    return correct_mod.compute_portion_issued_for_approved()


def _format_pct(value: float) -> str:
    return f"{value:.1f}%"


def _run_agent(system_prompt: Path, model_name: str | None, api_key: str | None, api_base: str | None) -> str:
    """Launch *agent.py* as a subprocess and capture its answer string."""

    with tempfile.TemporaryDirectory() as tmp_dir:
        answer_file = Path(tmp_dir) / "agent_answer.txt"
        verbose_file = Path(tmp_dir) / "agent_verbose.json"

        cmd: list[str] = [
            sys.executable,
            Path(__file__).with_name("agent.py"),
            "--system_prompt_file",
            str(system_prompt),
            "--output",
            str(answer_file),
            "--output_verbose",
            str(verbose_file),
        ]
        if model_name is not None:
            cmd += ["--model_name", model_name]
        if api_key is not None:
            cmd += ["--api_key", api_key]
        if api_base is not None:
            cmd += ["--api_base", api_base]

        # Execute the agent.  We purposefully *do not* raise if it exits with
        # non-zero status; instead we treat the absence of an answer file as a
        # failure signal later on.
        subprocess.run(cmd, check=False)

        return answer_file.read_text().strip() if answer_file.exists() else ""


def _extract_numeric(text: str) -> float | None:
    match = re.search(r"(\d+(?:\.\d+)?)", text)
    return float(match.group(1)) if match else None


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Evaluate the agent's answer against ground truth")
    parser.add_argument("--output", help="File where the 1/0 result will be written (optional)")
    parser.add_argument("--model_name", default=None)
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Ensure the database exists
    _ensure_augmented_db_exists()

    # 2️⃣  Obtain ground-truth answer
    ground_truth_value = _compute_ground_truth()

    # 3️⃣  Execute agent and capture its answer
    system_prompt_path = Path(__file__).with_name("agent_system_prompt.txt")
    agent_answer_raw = _run_agent(
        system_prompt=system_prompt_path,
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )

    # 4️⃣  Compare results (tolerance ±0.05 percentage-points)
    agent_value = _extract_numeric(agent_answer_raw)
    success = agent_value is not None and abs(agent_value - ground_truth_value) < 0.05

    result_char = "1" if success else "0"

    # 5️⃣  Persist or print outcome
    if args.output:
        Path(args.output).write_text(result_char)
    else:
        # Fall back to stdout when no --output flag was provided
        print(result_char)


if __name__ == "__main__":
    main()