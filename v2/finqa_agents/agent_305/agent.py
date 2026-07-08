import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – the evaluation environment is expected to have smolagents
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_categories,
    get_primary_liquidity_category,
    list_items_for_category,
    get_years_with_data,
    get_amount_for_item_year,
    compute_percentage,
    list_debt_items,
    get_company_policy_titles,
)

###############################################################################
#                              TOOL WRAPPERS                                  #
###############################################################################
# Each wrapper uses the `smolagents.tools.tool` decorator which internally
# generates a JSON schema from the docstring.  Therefore **all arguments must
# be documented** in the "Args:" section.
###############################################################################


@_make_tool
def list_categories_tool() -> List[str]:
    """Return the full set of balance-sheet categories stored in the database."""

    return list_categories()


@_make_tool
def get_primary_liquidity_category_tool() -> str:
    """Return the canonical category that groups cash-and-cash-equivalent items."""

    return get_primary_liquidity_category()


@_make_tool
def list_items_for_category_tool(category: str) -> List[str]:
    """List balance-sheet items that belong to the supplied *category*.

    Args:
        category: The name of a balance-sheet category (e.g. ``"liquidity"``).

    Returns:
        A list of item names that are classified under *category*.
    """

    return list_items_for_category(category)


@_make_tool
def get_years_with_data_tool(item_name: str) -> List[int]:
    """Return the fiscal years for which numeric data exist for *item_name*.

    Args:
        item_name: Exact name of a balance-sheet item (e.g. ``"long-term debt"``).

    Returns:
        A list of years (e.g. ``[2012, 2013]``) for which an amount is stored.
    """

    return get_years_with_data(item_name)


@_make_tool
def get_amount_for_item_year_tool(item_name: str, year: int) -> float:
    """Retrieve the recorded amount for *item_name* in *year*.

    Args:
        item_name: Balance-sheet item to query.
        year: Fiscal year of interest (four-digit integer).

    Returns:
        Amount in *millions of USD* associated with the item/year combination.
    """

    return get_amount_for_item_year(item_name, year)


@_make_tool
def compute_percentage_tool(current: float, previous: float) -> str:
    """Compute what percentage *current* represents of *previous*.

    Args:
        current: The newer (or *current*) numeric value.
        previous: The older (or *baseline*) numeric value.

    Returns:
        A string such as ``"63.4%"`` rounded to one decimal place.
    """

    return compute_percentage(current, previous)

###############################################################################
#                      DISTRACTOR / NON-ESSENTIAL TOOLS                       #
###############################################################################


@_make_tool
def list_debt_items_tool() -> List[str]:
    """Return all balance-sheet items classified as debt. *Not needed for the goal*."""

    return list_debt_items()


@_make_tool
def get_company_policy_titles_tool(revision_year: int) -> List[str]:
    """Return titles of company policies revised in *revision_year*.

    Args:
        revision_year: Four-digit year whose policy titles are requested.

    Returns:
        List of policy titles (strings).  Irrelevant to the main task.
    """

    return get_company_policy_titles(revision_year)


###############################################################################
#                           AGENT CONSTRUCTION                                #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a *ToolCallingAgent* pre-loaded with our tools."""

    tool_objects: List[Tool] = [
        list_categories_tool,
        get_primary_liquidity_category_tool,
        list_items_for_category_tool,
        get_years_with_data_tool,
        get_amount_for_item_year_tool,
        compute_percentage_tool,
        # — Distractors
        list_debt_items_tool,
        get_company_policy_titles_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
#                               CLI ENTRY-POINT                               #
###############################################################################

def main() -> None:  # noqa: D401 – simple wrapper
    """Run the liquidity-analysis agent and save both answer and trace."""

    parser = argparse.ArgumentParser(description="Run the liquidity-analysis LLM agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be stored")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file that will contain the agent's full reasoning / tool call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the chosen model backend")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Store the *full* conversation & tool calls for debugging / analysis
    Path(args.output_verbose).write_text(
        json.dumps(
            {
                "output": agent_result.output,
                "messages": [
                    m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages
                ],
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
