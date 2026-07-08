import argparse
import json
from pathlib import Path
from typing import List, Dict, Tuple, Optional

from smolagents import ToolCallingAgent  # type: ignore
from smolagents.models import OpenAIModel  # type: ignore
from smolagents.tools import tool as _tool  # type: ignore

# ---------------------------------------------------------------------------
# Import domain-specific helpers from the augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_categories,
    list_categories_by_group,
    get_beginning_balance,
    get_ending_balance,
    get_category_balances,
    compute_net_change_for_category,
    sum_balances,
    get_group_aggregate,
    list_available_years,
)

###############################################################################
# Wrapper functions – each is exposed to the LLM via the @tool decorator.
# IMPORTANT:  *smolagents* needs every parameter documented in the docstring
# so that it can build a JSON schema.  The previous version missed those
# descriptions and crashed; this file fixes that.
###############################################################################

@_tool
def list_all_categories_tool(year: Optional[int] = None) -> List[str]:
    """Return every derivative category that has at least one balance entry.

    Args:
        year (int, optional):  If supplied, restrict the list to categories that
            have data for the given fiscal year (for example ``2013``).  If
            omitted, the list spans *all* years in the database.

    Returns:
        List[str]:  A lexicographically-sorted list of category names.
    """
    return list_all_categories(year)


@_tool
def list_categories_by_group_tool(grouping: str, year: Optional[int] = None) -> List[str]:
    """List categories whose ``grouping`` column equals *grouping*.

    Args:
        grouping (str):  Textual label in the ``grouping`` column, e.g.
            ``"derivative_component"`` or ``"other"`` (case-insensitive).
        year (int, optional):  When provided, only categories that have data
            for *that* year are returned; otherwise the list is year-agnostic.

    Returns:
        List[str]:  Category names that satisfy the filters, sorted A→Z.
    """
    return list_categories_by_group(grouping, year)


@_tool
def get_beginning_balance_tool(category: str, year: int) -> float:
    """Fetch the beginning-of-year Level-3 balance (in millions).

    Args:
        category (str): The derivative category whose balance you want (e.g.,
            ``"credit"``, ``"commodities"``).
        year (int):     Fiscal year of interest, such as ``2013``.

    Returns:
        float: The beginning-of-year balance expressed in millions of USD.
    """
    return get_beginning_balance(category, year)


@_tool
def get_ending_balance_tool(category: str, year: int) -> float:
    """Fetch the end-of-year Level-3 balance (in millions).

    Args:
        category (str): The derivative category whose balance you want.
        year (int):     Fiscal year of interest.

    Returns:
        float: The end-of-year balance expressed in millions of USD.
    """
    return get_ending_balance(category, year)


@_tool
def get_category_balances_tool(category: str, year: int) -> Dict[str, float]:
    """Return *both* beginning and ending balances for one category/year.

    Args:
        category (str): The derivative category (e.g., ``"equities"``).
        year (int):     Fiscal year.

    Returns:
        Dict[str, float]: A mapping ``{"beginning": x, "ending": y}`` where
        each value is expressed in millions of USD.
    """
    return get_category_balances(category, year)


@_tool
def compute_net_change_for_category_tool(category: str, year: int) -> float:
    """Convenience helper – ending minus beginning for a single category.

    Args:
        category (str): The derivative category.
        year (int):     Fiscal year.

    Returns:
        float: Net change (ending ‑ beginning) in millions of USD.
    """
    return compute_net_change_for_category(category, year)


@_tool
def sum_balances_tool(categories: List[str], year: int) -> Tuple[float, float]:
    """Aggregate balances over multiple categories.

    Args:
        categories (List[str]):  List of category names to aggregate.
        year (int):             Fiscal year.

    Returns:
        Tuple[float, float]:  ``(sum_beginning, sum_ending)`` – both expressed
        in millions of USD.
    """
    return sum_balances(categories, year)


@_tool
def get_group_aggregate_tool(grouping: str, year: int) -> Dict[str, float]:
    """Aggregate balances for every category whose grouping equals *grouping*.

    Args:
        grouping (str): Group label such as ``"derivative_component"``.
        year (int):     Fiscal year.

    Returns:
        Dict[str, float]: Mapping with keys ``"beginning"`` and ``"ending"``
        summarising the aggregated balances (millions USD).
    """
    return get_group_aggregate(grouping, year)


@_tool
def list_available_years_tool() -> List[int]:
    """Enumerate every fiscal year for which any data exists.

    Returns:
        List[int]: Sorted list of year numbers, e.g. ``[2012, 2013, 2014]``.
    """
    return list_available_years()


# ---------------------------------------------------------------------------
# Helper: build a ToolCallingAgent wired to the above tools
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return the smolagents **ToolCallingAgent**.

    Args:
        model_name (str):  HuggingFace or OpenAI chat-model identifier.
        api_key (str | None):  Provider API key (OpenAI-style); ``None`` if the
            environment variable already contains it or the backend is local.
        api_base (str | None): Optional custom base URL for self-hosted model.

    Returns:
        ToolCallingAgent: Ready-to-run agent object.
    """

    tools = [
        list_all_categories_tool,
        list_categories_by_group_tool,
        get_beginning_balance_tool,
        get_ending_balance_tool,
        get_category_balances_tool,
        compute_net_change_for_category_tool,
        sum_balances_tool,
        get_group_aggregate_tool,
        list_available_years_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=2,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Level-3 derivatives QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (if any)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
