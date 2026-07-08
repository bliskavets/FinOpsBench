import argparse
import json
from pathlib import Path
import sys

# Ensure the augmented synthetic DB exists (idempotent)
from synthetic_db_generator_augmented import create_db as _create_augmented_db
_create_augmented_db(Path("synthetic_finance.db"))

# ---------------------------------------------------------------------------
# Ground-truth logic (deterministic reference)
# ---------------------------------------------------------------------------
import correct_plan_augmented as _gold

# ---------------------------------------------------------------------------
# Agent implementation (tool-calling LLM)
# ---------------------------------------------------------------------------
import agent as _agent_mod


###############################################################################
# Helper functions
###############################################################################

def _compute_ground_truth() -> str:
    """Derive the correct answer using the deterministic reference pipeline."""
    total_2006 = _gold.compute_total_recurring_capex(2006)
    total_2007 = _gold.compute_total_recurring_capex(2007)
    return _gold.calculate_percentage_change(total_2006, total_2007).strip()


def _run_agent(model_name: str | None = None, api_key: str | None = None, api_base: str | None = None) -> str:
    """Run the tool-calling agent on the system prompt and return its answer."""

    system_prompt = Path("agent_system_prompt.txt").read_text()

    agent_instance = _agent_mod.build_agent(
        model_name=model_name or "gpt-3.5-turbo-0613",
        api_key=api_key,
        api_base=api_base,
    )

    result = agent_instance.run(system_prompt)
    # The smolagents `run` method returns an object whose `.output` attr is
    # guaranteed to contain the final answer as a string.
    return result.output.strip() if hasattr(result, "output") else str(result).strip()


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    """Compare the agent’s answer against the ground truth and emit 1/0."""

    parser = argparse.ArgumentParser(
        description="Test the agent against the reference answer. If --output is omitted, the result is printed to stdout.",
        add_help=True,
    )
    parser.add_argument("--output", help="File where 1 (pass) or 0 (fail) will be written")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Compute answers
    # ---------------------------------------------------------------------
    try:
        gold_answer = _compute_ground_truth()
        agent_answer = _run_agent(args.model_name, args.api_key, args.api_base)

        # Normalise answers: trim whitespace & lowercase for robustness
        normalise = lambda s: s.strip().lower()
        passed = int(normalise(agent_answer) == normalise(gold_answer))
    except Exception as exc:  # Any unexpected failure counts as a wrong answer
        passed = 0
        debug_payload = {"error": str(exc)}
        # Persist debug information if an --output file was requested
        if args.output:
            Path(str(args.output) + ".debug.json").write_text(json.dumps(debug_payload, indent=2))
        else:
            # No output file → print debug info so it’s visible in logs
            print(json.dumps(debug_payload, indent=2), file=sys.stderr)

    # ---------------------------------------------------------------------
    # 2️⃣  Persist / print result
    # ---------------------------------------------------------------------
    if args.output:
        Path(args.output).write_text(str(passed))
    else:
        print(passed)


if __name__ == "__main__":
    main()
