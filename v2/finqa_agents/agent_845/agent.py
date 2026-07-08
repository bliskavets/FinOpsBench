import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

###############################################################################
# External dependency (present in evaluation environment)                     #
###############################################################################
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required in the evaluation environment."
    ) from exc

###############################################################################
# Domain-specific helpers (augmented tool-set for the finance scenario)       #
###############################################################################
from tools_augmented import (
    list_items_by_category as _list_items_by_category,
    get_amount_for_item_period as _get_amount_for_item_period,
    fetch_category_amounts as _fetch_category_amounts,
    top_positive_variances as _top_positive_variances,
    total_amount_for_category as _total_amount_for_category,
)

###############################################################################
# Wrap raw functions with @tool decorator so they can be called by the agent  #
# NOTE: smolagents parses Google-style *Args* / *Returns* blocks.             #
###############################################################################

@_make_tool
def list_items_by_category_tool(category: str) -> List[str]:
    """Return all line-item names that belong to *category*.

    Args:
        category: Category key, e.g. "net_revenue_variance".

    Returns:
        A list of item names (alphabetically sorted).
    """
    return _list_items_by_category(category)


@_make_tool
def get_amount_for_item_period_tool(item_name: str, period: str) -> float:
    """Return the numeric *amount* for ``item_name`` within ``period``.

    Args:
        item_name: Exact line-item name, for example "volume/weather".
        period: Comparison period key, for example "2011_vs_2010".

    Returns:
        The amount stored in the database for the requested combination.
    """
    return _get_amount_for_item_period(item_name, period)


@_make_tool
def fetch_category_amounts_tool(period: str, category: str) -> Dict[str, float]:
    """Return a mapping of every item in *category* to its amount in *period*.

    Args:
        period: Comparison period key, e.g. "2011_vs_2010".
        category: Category key, e.g. "net_revenue_variance".

    Returns:
        Dictionary mapping ``item_name -> amount`` for that category / period.
    """
    return _fetch_category_amounts(period, category)


@_make_tool
def top_positive_variances_tool(period: str, category: str, top_n: int = 3) -> List[Tuple[str, float]]:
    """Return the *top_n* positive variances for *category* within *period*.

    Args:
        period: Comparison period, e.g. "2011_vs_2010".
        category: Category key, e.g. "net_revenue_variance".
        top_n: Number of largest positive items to return (default: 3).

    Returns:
        List of ``(item_name, amount)`` tuples sorted by descending amount.
    """
    return _top_positive_variances(period, category, top_n)


@_make_tool
def total_amount_for_category_tool(period: str, category: str) -> float:
    """Return the aggregate amount for all items in *category* within *period*.

    Args:
        period: Comparison period key, e.g. "2011_vs_2010".
        category: Category key whose items will be summed.

    Returns:
        The summed amount for the requested category and period.
    """
    return _total_amount_for_category(period, category)


# List of tool callables provided to the agent
TOOLS = [
    list_items_by_category_tool,
    get_amount_for_item_period_tool,
    fetch_category_amounts_tool,
    top_positive_variances_tool,
    total_amount_for_category_tool,
]

###############################################################################
# Agent factory                                                               #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent.

    Args:
        model_name: Name of the chat model to use (defaults to OpenAI gpt-3.5-turbo-0613).
        api_key: Optional API key for the LLM provider.
        api_base: Optional alternative base URL for the LLM provider.

    Returns:
        Configured ``ToolCallingAgent`` instance.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,
        verbosity_level=0,  # keep stdout clean; detailed trace is persisted separately
        return_full_result=True,
    )

###############################################################################
# Helper to serialise message objects to JSON                                 #
###############################################################################

def _serialise_messages(messages: List[Any]) -> List[Any]:
    """Convert *messages* into JSON-serialisable data structures."""
    serialised: List[Any] = []
    for m in messages:
        try:
            json.dumps(m)
            serialised.append(m)
        except TypeError:
            serialised.append(str(m))
    return serialised

###############################################################################
# Command-line interface                                                      #
###############################################################################

def main() -> None:  # noqa: D401 – imperative mood
    """Run the agent with the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Load system prompt --------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run agent ---------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist final answer -----------------------------------------------
    final_answer: str = str(agent_result.output).strip()
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # 4️⃣  Persist verbose trace ----------------------------------------------
    verbose_payload: Dict[str, Any] = {
        "answer": final_answer,
        "messages": _serialise_messages(agent_result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()