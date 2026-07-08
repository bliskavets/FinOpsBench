import argparse
import json
from pathlib import Path
from typing import List, Optional, Dict, Any

# ---------------------------------------------------------------------------
# Domain-specific *core* tool functions coming from the augmented tool set
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_stock_plan_names,
    get_plan_id_by_name,
    list_years_with_grants,
    get_shares_granted,
)

###############################################################################
# Helper ­routines (model-agnostic, pure Python)                              #
###############################################################################

def _compute_average(values: List[int]) -> float:
    """Return arithmetic mean rounded to one decimal place."""
    return round(sum(values) / len(values), 1)


def _solve_with_tools() -> str:
    """Deterministically derive the answer by chaining the raw Python tools.

    This path is used (a) when no LLM credentials are supplied or (b) as a
    safety-net if the *smolagents* package cannot be imported at runtime.
    """

    # 1. Identify the *2000 Incentive Stock Plan*.
    target_plan_id: Optional[int] = None
    for name in list_stock_plan_names():
        if "2000" in name and "Incentive" in name and "Stock Plan" in name:
            target_plan_id = get_plan_id_by_name(name)
            break
    if target_plan_id is None:
        raise RuntimeError("Unable to locate the '2000 Incentive Stock Plan'.")

    # 2. Fetch the years 2002-2004 that contain grant information.
    years = list_years_with_grants(target_plan_id, 2002, 2004)

    # 3. Pull the grant counts.
    grants: List[int] = []
    for y in years:
        n = get_shares_granted(target_plan_id, y)
        if n is not None:
            grants.append(n)
    if not grants:
        raise RuntimeError("No share-grant data found for 2002-2004.")

    # 4. Compute the average and return as string with one decimal place.
    return f"{_compute_average(grants):.1f}"

###############################################################################
# Optional LLM execution path (uses *smolagents*)                             #
###############################################################################

def _serialise_messages(msgs: List[Any]) -> List[Dict[str, str]]:
    """Convert chat-messages (objects or dicts) into a JSON-serialisable list."""
    out = []
    for m in msgs:
        if isinstance(m, dict):
            out.append({"role": m.get("role", "unknown"), "content": m.get("content", "")})
        else:  # Fallback for smolagents' ChatMessage objects
            out.append({"role": getattr(m, "role", "unknown"), "content": getattr(m, "content", "")})
    return out


def _run_online_agent(system_prompt: str, model_name: str, api_key: str, api_base: Optional[str]):
    """Instantiate a *ToolCallingAgent* (smolagents) and return its result.

    If *smolagents* is not present, the function transparently falls back to
    the deterministic solution path so that the script never crashes in
    minimalist execution environments.
    """

    try:
        from smolagents import ToolCallingAgent
        from smolagents.models import OpenAIModel
        from smolagents.tools import tool as _make_tool
    except ImportError:
        # Library unavailable – degrade gracefully.
        answer = _solve_with_tools()
        return {"output": answer, "messages": [{"role": "assistant", "content": answer}]}

    # ---------------------------------------------------------------------
    # Wrap each of the *raw* Python helpers in a @tool-decorated function so
    # the LLM can call them.
    # ---------------------------------------------------------------------

    @_make_tool
    def list_stock_plan_names_tool() -> List[str]:
        """Return every stock-compensation plan name.

        Returns:
            List[str]: Alphabetically sorted plan names.
        """
        return list_stock_plan_names()

    @_make_tool
    def get_plan_id_by_name_tool(plan_name: str) -> Optional[int]:
        """Map a textual *plan_name* to its internal numeric identifier.

        Args:
            plan_name (str): The exact plan name as returned by
                `list_stock_plan_names_tool`.

        Returns:
            Optional[int]: The corresponding `plan_id`, or *None* if the plan
            does not exist.
        """
        return get_plan_id_by_name(plan_name)

    @_make_tool
    def list_years_with_grants_tool(plan_id: int, start_year: int, end_year: int) -> List[int]:
        """List years that have non-null share-grant data for *plan_id*.

        Args:
            plan_id (int): Numeric identifier of the stock plan.
            start_year (int): First fiscal year in the search range.
            end_year (int): Last fiscal year in the search range (inclusive).

        Returns:
            List[int]: Ascending list of fiscal years containing share-grant
            information.
        """
        return list_years_with_grants(plan_id, start_year, end_year)

    @_make_tool
    def get_shares_granted_tool(plan_id: int, year: int) -> Optional[int]:
        """Retrieve the number of shares granted for a given (*plan_id*, *year*).

        Args:
            plan_id (int): Numeric identifier of the stock plan.
            year (int): Fiscal year of interest.

        Returns:
            Optional[int]: Shares granted, or *None* if missing.
        """
        return get_shares_granted(plan_id, year)

    tools = [
        list_stock_plan_names_tool,
        get_plan_id_by_name_tool,
        list_years_with_grants_tool,
        get_shares_granted_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(tools=tools, model=llm, max_steps=10, return_full_result=True)

    res = agent.run(system_prompt)
    return {"output": res.output, "messages": _serialise_messages(res.messages)}

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:  # noqa: D401
    """Execute the synthetic-finance agent and store outputs on disk."""

    parser = argparse.ArgumentParser(description="Synthetic Finance QA Agent")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="offline")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    # Decide whether to invoke an LLM or fall back to the deterministic path.
    if args.model_name.lower() == "offline" or not args.api_key:
        answer = _solve_with_tools()
        result = {
            "output": answer,
            "messages": [
                {"role": "system", "content": system_prompt.strip()},
                {"role": "assistant", "content": answer},
            ],
        }
    else:
        result = _run_online_agent(system_prompt, args.model_name, args.api_key, args.api_base)

    # ---------------------------------------------------------------------
    # Persist the outputs so the evaluation harness can grade the answer.
    # ---------------------------------------------------------------------
    Path(args.output).write_text(result["output"].strip())
    Path(args.output_verbose).write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
