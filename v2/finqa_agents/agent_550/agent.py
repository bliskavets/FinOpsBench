import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

from smolagents.models import OpenAIModel
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as make_tool
except ImportError:  # pragma: no cover – evaluation environment will have smolagents
    raise ImportError("The 'smolagents' package is required. Install via `pip install smolagents`.")

# ---------------------------------------------------------------------------
# Domain-specific primitive functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_reporting_years,
    get_year_end_case_count,
    calculate_net_change,
    summarise_year_movements,
    list_lawsuit_statuses,
    get_lawsuit_count_by_status,
)

###############################################################################
# ⚙️  Wrap each primitive function with @tool so that smolagents can expose it
###############################################################################

@make_tool
def list_reporting_years_tool() -> List[int]:
    """Return a sorted list of calendar years for which asbestos-case data exist.

    Returns:
        List[int]: An ascending list of years (e.g., ``[2008, 2009, 2010]``).
    """
    return list_reporting_years()


@make_tool
def get_year_end_case_count_tool(year: int) -> int:
    """Get the number of outstanding asbestos cases as of **31-Dec** for a year.

    Args:
        year (int): Calendar year to query (e.g., ``2010``).

    Returns:
        int: Case count recorded on 31-Dec of *year*.
    """
    return get_year_end_case_count(year)


@make_tool
def calculate_net_change_tool(begin: int, end: int) -> int:
    """Calculate the net change between two balances.

    Args:
        begin (int): Beginning balance.
        end   (int): Ending balance.

    Returns:
        int: ``end − begin`` (negative ⇒ net decrease).
    """
    return calculate_net_change(begin, end)


@make_tool
def summarise_year_movements_tool(year: int) -> Dict[str, int]:
    """Return signed activity-line quantities for a given *year*.

    Args:
        year (int): Calendar year whose movements should be summarised.

    Returns:
        Dict[str, int]: Mapping from movement label (e.g., *"New cases filed"*)
        to its signed quantity.
    """
    return summarise_year_movements(year)


###############################################################################
# Distraction / noise tools – they work but are **not required** for the task
###############################################################################

@make_tool
def list_lawsuit_statuses_tool() -> List[str]:
    """List distinct lawsuit-status values appearing in a general registry.

    Returns:
        List[str]: Distinct values from the ``status`` column (e.g., ``["closed", "pending"]``).
    """
    return list_lawsuit_statuses()


@make_tool
def get_lawsuit_count_by_status_tool(status: str) -> int:
    """Count lawsuits whose *status* matches the supplied value.

    Args:
        status (str): Status to match (case-insensitive).

    Returns:
        int: Number of rows whose ``status`` equals *status*.
    """
    return get_lawsuit_count_by_status(status)


# ---------------------------------------------------------------------------
# Helper to construct the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str,
                api_key: Optional[str] = None,
                api_base: Optional[str] = None) -> ToolCallingAgent:
    """Create a *smolagents* ``ToolCallingAgent`` wired to the tools above."""

    toolset = [
        list_reporting_years_tool,
        get_year_end_case_count_tool,
        calculate_net_change_tool,
        summarise_year_movements_tool,
        list_lawsuit_statuses_tool,
        get_lawsuit_count_by_status_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the asbestos-case QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning & tool calls.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name.")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider (if needed).")
    parser.add_argument("--api_base", default=None, help="Custom base URL for the LLM endpoint.")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(str(agent_result.output).strip())

    verbose_payload = {
        "output": agent_result.output,
        "messages": [str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
