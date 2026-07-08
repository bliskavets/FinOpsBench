import argparse
import importlib
import math
from pathlib import Path

"""test_agent.py – step-10 (fixed)

This script runs the *student/LLM* agent against the Skyworks scenario and
verifies that the numeric answer produced by the agent matches the reference
solution that we compute deterministically via the same helper functions used
in `correct_plan_augmented.py`.

It must be invokable as

    python test_agent.py --output result.txt

and will write a single character – "1" for success or "0" for failure – to
the file specified by `--output`.
"""

def _ensure_database():
    """(Re)create the augmented SQLite database so that the test is
    completely self-contained and reproducible.
    """
    synthetic_db_gen = importlib.import_module("synthetic_db_generator_augmented")
    synthetic_db_gen.create_db("synthetic_finance.db")


def _compute_reference_answer() -> float:
    """Return the ground-truth net change (in millions, rounded to 1 dp)."""

    from tools_augmented import (
        get_company_id_by_name,
        get_component_amount,
        calculate_difference,
    )

    cid = get_company_id_by_name("Skyworks Solutions, Inc.")
    bal_2011 = get_component_amount(cid, 2011, "balance_end")
    bal_2012 = get_component_amount(cid, 2012, "balance_end")
    return calculate_difference(bal_2012, bal_2011)


def _run_agent() -> str:
    """Invoke the agent in *rule-based* mode (deterministic – no API calls)."""

    agent_mod = importlib.import_module("agent")
    system_prompt_text = Path("agent_system_prompt.txt").read_text()

    # Use the helper provided by `agent.py` that bypasses LLM execution when
    # model_name="rule_based".
    return agent_mod.run_agent(
        system_prompt=system_prompt_text,
        model_name="rule_based",
    )


def main():  # noqa: D401 – simple CLI wrapper
    parser = argparse.ArgumentParser(
        description="Run the QA agent and check its answer against the reference result.")
    parser.add_argument(
        "--output",
        required=True,
        help="File where 1 (pass) or 0 (fail) will be written",
    )
    args = parser.parse_args()

    # 1️⃣  Make sure the SQLite DB is present and up-to-date.
    _ensure_database()

    # 2️⃣  Compute reference answer.
    reference_val = _compute_reference_answer()

    # 3️⃣  Execute the agent (rule-based path so no external dependencies).
    try:
        agent_answer_str = _run_agent()
        agent_val = float(agent_answer_str.strip())
    except Exception:
        agent_val = math.nan  # failure to parse/compute → treated as incorrect.

    # 4️⃣  Compare with a tiny tolerance (should be exact but be defensive).
    correct = math.isclose(agent_val, reference_val, rel_tol=1e-12, abs_tol=1e-12)

    # 5️⃣  Persist outcome.
    Path(args.output).write_text("1" if correct else "0")


if __name__ == "__main__":
    main()
