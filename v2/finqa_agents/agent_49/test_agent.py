import argparse
import json
from pathlib import Path
import sys
from typing import Optional

# ---------------------------------------------------------------------------
# Ensure the augmented synthetic database exists (idempotent operation)
# ---------------------------------------------------------------------------
try:
    from synthetic_db_generator_augmented import build_augmented_db
except ImportError as exc:  # pragma: no cover
    raise SystemExit("synthetic_db_generator_augmented.py is missing – cannot run tests.") from exc

DB_PATH = "synthetic_finance.db"

# Always (re-)create the DB so we test against a known state
build_augmented_db(DB_PATH)

# ---------------------------------------------------------------------------
# Import ground-truth logic to compute the expected answer
# ---------------------------------------------------------------------------
try:
    from correct_plan_augmented import compute_avg_beginning_balance_thousands
except ImportError as exc:  # pragma: no cover
    raise SystemExit("correct_plan_augmented.py is missing – cannot run tests.") from exc

CORRECT_ANSWER = str(compute_avg_beginning_balance_thousands([2017, 2016, 2015]))

# ---------------------------------------------------------------------------
# Import the agent after DB is ready (agent may import tools that query DB)
# ---------------------------------------------------------------------------
try:
    from agent import build_agent  # noqa: E402  (import after DB build is intentional)
except Exception as exc:  # pragma: no cover
    raise SystemExit(f"Failed to import agent.py: {exc}") from exc

###############################################################################
# Helper – run the ToolCallingAgent and collect its raw answer                #
###############################################################################

def run_agent(system_prompt_file: str,
              model_name: str,
              api_key: Optional[str],
              api_base: Optional[str]) -> str:
    """Instantiate the agent and execute it against `system_prompt_file`.

    Returns the agent's *raw* answer as a trimmed string.
    """
    system_prompt: str = Path(system_prompt_file).read_text()
    agent = build_agent(model_name=model_name, api_key=api_key, api_base=api_base)

    result = agent.run(system_prompt)
    return result.output.strip()

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compare the agent's answer with the ground-truth result. \n"
                    "If they match (after simple normalisation), output 1; otherwise 0.")

    # All arguments have sensible defaults so that the script can be invoked
    # without any command-line flags (the previous iteration failed when none
    # were supplied).
    parser.add_argument("--system_prompt_file", default="agent_system_prompt.txt",
                        help="Path to the system prompt text file (default: agent_system_prompt.txt)")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613",
                        help="Chat model to use (default: gpt-3.5-turbo-0613)")
    parser.add_argument("--api_key", default=None, help="Optional API key")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    parser.add_argument("--output", default="test_agent_result.txt",
                        help="File where 1 (pass) or 0 (fail) will be written (default: test_agent_result.txt)")
    args = parser.parse_args()

    # ----------------------------------------------------------------------
    # Execute the agent – any runtime failure counts as an automatic fail
    # ----------------------------------------------------------------------
    try:
        agent_answer = run_agent(
            system_prompt_file=args.system_prompt_file,
            model_name=args.model_name,
            api_key=args.api_key,
            api_base=args.api_base,
        )
    except Exception as exc:
        Path(args.output).write_text("0")
        print(f"Agent execution failed: {exc}", file=sys.stderr)
        return

    # ----------------------------------------------------------------------
    # Compare answers (remove commas and surrounding whitespace)            
    # ----------------------------------------------------------------------
    def _normalise(s: str) -> str:
        return s.replace(",", "").strip()

    passed = _normalise(agent_answer) == _normalise(CORRECT_ANSWER)

    Path(args.output).write_text("1" if passed else "0")

    # Optional diagnostic output to stderr (useful during local debugging)
    print(f"Agent answer: {agent_answer} | Expected: {CORRECT_ANSWER} | Pass: {passed}", file=sys.stderr)


if __name__ == "__main__":
    main()