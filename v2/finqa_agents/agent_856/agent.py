import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as _mk_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers (backed by the augmented SQLite DB)
# ---------------------------------------------------------------------------
import tools_augmented as db

###############################################################################
# Tool wrappers – each becomes a *callable* tool for the LLM agent           #
###############################################################################

@_mk_tool
def list_available_years() -> List[int]:
    """Return all fiscal years that have *net-revenue* data.

    Returns:
        A list of fiscal years in ascending order.
    """
    return db.list_available_years()


@_mk_tool
def get_net_revenue(year: int) -> float:
    """Return the company’s net revenue for a given year.

    Args:
        year: Fiscal year (e.g., 2016).

    Returns:
        Net revenue expressed in **millions of USD**.
    """
    return db.get_net_revenue(year)


@_mk_tool
def compute_net_revenue_change(from_year: int, to_year: int) -> float:
    """Compute the year-on-year change in net revenue.

    Args:
        from_year: Starting fiscal year (e.g., 2015).
        to_year:   Ending fiscal year   (e.g., 2016).

    Returns:
        Net-revenue delta in millions of USD calculated as
        *net_revenue(to_year) − net_revenue(from_year)*.
    """
    return db.compute_net_revenue_change(from_year, to_year)


@_mk_tool
def list_variance_categories() -> List[str]:
    """List all variance *categories* recorded in the database.

    Returns:
        Category names in alphabetical order.
    """
    return db.list_variance_categories()


@_mk_tool
def list_items_in_category(category_name: str) -> List[str]:
    """List variance items that belong to a specific category.

    Args:
        category_name: Name of the category exactly as stored in the DB.

    Returns:
        All variance item names inside that category (alphabetical order).
    """
    return db.list_items_in_category(category_name)


@_mk_tool
def get_item_id(item_name: str) -> int:
    """Retrieve the internal *item_id* for a variance item.

    Args:
        item_name: Human-readable variance item name (case-insensitive).

    Returns:
        The integer *item_id* used internally by the database.
    """
    return db.get_item_id(item_name)


@_mk_tool
def get_variance_amount(item_id: int, from_year: int, to_year: int) -> float:
    """Return the variance amount for a particular item and year window.

    Args:
        item_id:   Internal identifier obtained via ``get_item_id``.
        from_year: Starting fiscal year of the window.
        to_year:   Ending fiscal year of the window.

    Returns:
        Variance amount in millions of USD (can be negative).
    """
    return db.get_variance_amount(item_id, from_year, to_year)


@_mk_tool
def list_items_with_variance_window(from_year: int, to_year: int) -> List[str]:
    """List variance items that have data for a specific year-on-year window.

    Args:
        from_year: Starting fiscal year.
        to_year:   Ending fiscal year.

    Returns:
        Item names that have a recorded variance amount for that window.
    """
    return db.list_items_with_variance_window(from_year, to_year)

# ────────────────────────────────────────────────────────────────────────────
# Distraction / noise tools – *not required* for the optimal reasoning path
# ────────────────────────────────────────────────────────────────────────────

@_mk_tool
def get_operating_income(year: int) -> float:
    """Return operating income for a given year (noise).

    Args:
        year: Fiscal year.

    Returns:
        Operating income in millions of USD.
    """
    return db.get_operating_income(year)


@_mk_tool
def compute_operating_income_change(from_year: int, to_year: int) -> float:
    """Compute the change in operating income between two years (noise).

    Args:
        from_year: Starting fiscal year.
        to_year:   Ending fiscal year.

    Returns:
        Operating-income delta in millions of USD.
    """
    return db.compute_operating_income_change(from_year, to_year)

###############################################################################
# Assemble the agent                                                         #
###############################################################################

_ALL_TOOLS = [
    list_available_years,
    get_net_revenue,
    compute_net_revenue_change,
    list_variance_categories,
    list_items_in_category,
    get_item_id,
    get_variance_amount,
    list_items_with_variance_window,
    # noise
    get_operating_income,
    compute_operating_income_change,
]


def build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a *smolagents* ToolCallingAgent.

    Args:
        model_name: OpenAI-compatible chat-model ID (e.g., "gpt-3.5-turbo-0613").
        api_key:    OpenAI API key. If ``None``, smolagents will look at ``OPENAI_API_KEY`` env var.
        api_base:   Optional custom base URL for OpenAI-compatible endpoint.

    Returns:
        Configured ToolCallingAgent ready to be ``run`` with a system prompt.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=_ALL_TOOLS,
        model=model,
        max_steps=15,
        return_full_result=True,
        verbosity_level=20,
    )

###############################################################################
# CLI entry-point                                                            #
###############################################################################


def main() -> None:  # noqa: D401 – simple CLI wrapper
    """Run the agent on the supplied system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the Entergy QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's FINAL answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to write the full agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model for smolagents")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if not in ENV)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI-compatible base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    # 3️⃣  Persist final answer
    Path(args.output).write_text(run_result.output.strip())

    # 4️⃣  Persist verbose trace (JSON-serialisable)
    verbose_payload = {
        "output": run_result.output,
        "steps": getattr(run_result, "steps", None),
        "messages": getattr(run_result, "messages", None),
        "tool_call_history": getattr(run_result, "tool_call_history", None),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()
