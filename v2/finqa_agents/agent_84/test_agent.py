import argparse
import json
from pathlib import Path
from typing import Optional

# --- Internal modules -------------------------------------------------------
# Import *our* agent wrapper (must expose `build_agent` helper)
import agent  # noqa: F401 – used for its side-effects (tool registration)
from correct_plan_augmented import usd_sales, percentage_bigger

###############################################################################
# Helper functions
###############################################################################

def compute_ground_truth() -> str:
    """Deterministically compute the expected answer (no LLM involved)."""
    firth_rixson_sales = usd_sales("Firth Rixson", 2014)
    tital_sales = usd_sales("Tital", 2014)
    return percentage_bigger(firth_rixson_sales, tital_sales)


def run_agent(system_prompt_file: str, model_name: str, api_key: Optional[str], api_base: Optional[str]) -> str:
    """Instantiate the LLM agent and capture its final answer string."""
    # Read prompt
    system_prompt = Path(system_prompt_file).read_text(encoding="utf-8")

    # Build agent (defined in agent.py)
    ag = agent.build_agent(model_name=model_name, api_key=api_key, api_base=api_base)

    # Execute with the given prompt
    result = ag.run(system_prompt)
    return str(result.output).strip()

###############################################################################
# CLI entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Validate the agent's answer against ground-truth.")
    parser.add_argument("--system_prompt_file", default="agent_system_prompt.txt", help="Path to the system prompt")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model identifier to use")
    parser.add_argument("--api_key", default=None, help="Optional API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    parser.add_argument("--output", required=True, help="File where 1 (success) or 0 (failure) will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Ground-truth answer (deterministic)
    # ------------------------------------------------------------------
    expected_answer = compute_ground_truth().lower().strip()

    # ------------------------------------------------------------------
    # 2️⃣  Run the agent
    # ------------------------------------------------------------------
    try:
        agent_answer = run_agent(
            system_prompt_file=args.system_prompt_file,
            model_name=args.model_name,
            api_key=args.api_key,
            api_base=args.api_base,
        ).lower().strip()
    except Exception as exc:
        # Any exception counts as failure; write diagnostic to stderr
        print(f"[test_agent] Agent execution failed: {exc}")
        agent_answer = ""

    # ------------------------------------------------------------------
    # 3️⃣  Compare answers
    # ------------------------------------------------------------------
    success = int(agent_answer == expected_answer)

    # ------------------------------------------------------------------
    # 4️⃣  Persist result for the evaluation harness
    # ------------------------------------------------------------------
    Path(args.output).write_text(str(success), encoding="utf-8")


if __name__ == "__main__":
    main()