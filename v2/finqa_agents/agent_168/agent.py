import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent  # type: ignore
from smolagents.tools import tool as _make_tool  # decorator that registers the function as a tool

# ---------------------------------------------------------------------------
# Domain-specific Python functions implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_categories,
    get_amount_for_year_category,
    compute_ratio as _compute_ratio,  # avoid name clash with wrapper
    get_quarterly_sum,
    get_percentage_assumed_to_net,
    list_companies_by_domicile,
)

###############################################################################
#                               Tool wrappers                                #
###############################################################################

@_make_tool
def list_available_categories_tool(year: int) -> List[str]:
    """Return the premium categories stored for the provided *year*.

    Args:
        year: Four-digit fiscal year (e.g. ``2008``).

    Returns:
        A list of strings such as ``["direct", "ceded", "assumed", "net"]``.
    """
    return list_available_categories(year)


@_make_tool
def get_amount_for_year_category_tool(year: int, category: str) -> float:
    """Retrieve the annual amount for a *year* and *category*.

    Args:
        year: Four-digit fiscal year (e.g. ``2008``).
        category: Premium category name (case-insensitive) such as
            ``"direct"`` or ``"ceded"``.

    Returns:
        Monetary amount in millions of USD.
    """
    return get_amount_for_year_category(year, category)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float, precision: int = 2) -> float:
    """Compute *numerator / denominator* rounded to ``precision`` decimal places.

    Args:
        numerator: Value to be divided (float).
        denominator: Value that divides ``numerator`` (float).
        precision: Number of digits after the decimal point (default ``2``).

    Returns:
        The rounded ratio as a float.
    """
    return _compute_ratio(numerator, denominator, precision)


# --------------------------- supplementary tools --------------------------- #

@_make_tool
def get_quarterly_sum_tool(year: int, category: str) -> float:
    """Sum the four quarterly figures for *year* and *category*.

    Args:
        year: Four-digit fiscal year (e.g. ``2008``).
        category: Premium category name (e.g. ``"direct"``).

    Returns:
        The aggregated amount in millions of USD.
    """
    return get_quarterly_sum(year, category)


@_make_tool
def get_percentage_assumed_to_net_tool(year: int) -> str:
    """Return the stored percentage of assumed premiums to net premiums.

    Args:
        year: Four-digit fiscal year (e.g. ``2008``).

    Returns:
        A percentage string such as ``"25% ( 25 % )"``.
    """
    return get_percentage_assumed_to_net(year)


@_make_tool
def list_companies_by_domicile_tool(domicile: str) -> List[str]:
    """List company names incorporated in the specified *domicile*.

    Args:
        domicile: Country or jurisdiction (e.g. ``"Bermuda"``).

    Returns:
        A list of company names.  This tool is irrelevant for the target task
        but is provided to increase the problem's complexity.
    """
    return list_companies_by_domicile(domicile)

###############################################################################
#                               Agent builder                                #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a *smolagents* ``ToolCallingAgent`` wired to the above tools."""

    tools = [
        list_available_categories_tool,
        get_amount_for_year_category_tool,
        compute_ratio_tool,
        get_quarterly_sum_tool,
        get_percentage_assumed_to_net_tool,
        list_companies_by_domicile_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,          # generous limit
        verbosity_level=20,    # include reasoning chain in verbose output
        return_full_result=True,
    )
    return agent

###############################################################################
#                                 CLI entry                                  #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial-QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing agent reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI-compatible chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (or compatible)")
    parser.add_argument("--api_base", default=None, help="Alternate base URL for the API")
    args = parser.parse_args()

    # 1️⃣  Read system prompt -------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent --------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs ----------------------------------------------------
    Path(args.output).write_text(str(run_result.output).strip())

    verbose_payload = {
        "output": run_result.output,
        "messages": run_result.messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()