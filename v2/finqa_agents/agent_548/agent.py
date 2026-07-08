import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – the eval runner provides it
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (implemented in our environment)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_year_labels,
    list_categories,
    get_minimum_lease_amount,
    get_total_minimum_lease_payments,
    get_capital_interest_amount,
    list_misc_expenses,
)

###############################################################################
#                             ──  TOOL  WRAPPERS  ──                         #
###############################################################################


@_make_tool
def list_year_labels_tool(minimum_only: bool = True) -> List[str]:
    """Return year/label strings present in the database.

    Args:
        minimum_only: When True (default) return only labels that have
            *minimum* lease-amount records.  If False, return all labels.

    Returns:
        A list of label strings (e.g. ["2009", "2010", "later years", ...]).
    """

    return list_year_labels(minimum_only)


@_make_tool
def list_categories_tool() -> List[str]:
    """Return available lease categories, typically ``["capital", "operating"]``.

    Returns:
        A list of lease category names.
    """

    return list_categories()


@_make_tool
def get_minimum_lease_amount_tool(year_label: str, category: str) -> Optional[float]:
    """Return the minimum lease payment for a given year & category.

    Args:
        year_label: The schedule row label to query (e.g. "2009", "later years").
        category:   The lease category – either "operating" or "capital".

    Returns:
        The minimum lease payment (in millions of USD) if present, otherwise
        ``None``.
    """

    return get_minimum_lease_amount(year_label, category)


@_make_tool
def get_total_minimum_lease_payments_tool(component: str = "both") -> float:
    """Return the aggregate *total minimum* lease payments.

    Args:
        component: Which component to return – "operating", "capital", or
            "both" (sum of the two).  Default is "both".

    Returns:
        The requested total minimum lease payments (in millions of USD).
    """

    return get_total_minimum_lease_payments(component)


@_make_tool
def get_capital_interest_amount_tool() -> float:
    """Return the amount representing interest for capital leases (distractor).

    Returns:
        The interest component of capital-lease obligations, in millions USD.
    """

    return get_capital_interest_amount()


@_make_tool
def list_misc_expenses_tool(limit: int = 10) -> List[Dict[str, float]]:
    """Return rows from a miscellaneous expense table (irrelevant distractor).

    Args:
        limit: Maximum number of rows to return (default 10).

    Returns:
        A list of dicts with keys ``label`` and ``amount``.
    """

    return list_misc_expenses(limit)

###############################################################################
#                              AGENT FACTORY                                  #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent wired to our toolset."""

    tool_objects: List[Tool] = [
        list_year_labels_tool,
        list_categories_tool,
        get_minimum_lease_amount_tool,
        get_total_minimum_lease_payments_tool,
        get_capital_interest_amount_tool,
        list_misc_expenses_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent

###############################################################################
#                                   MAIN                                      #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Run the lease-analysis agent with tool usage.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing agent reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if using OpenAI backend)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (custom endpoints)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)  # returns an object with .output & .messages

    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()