import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel

# ---------------------------------------------------------------------------
# smolagents – core imports (raises early if missing)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – expected in eval env
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_item_name_to_id,
    list_years_with_data_for_item,
    fetch_amount_for_item_year,
    compute_average,
    get_total_debt_for_year,
    get_random_financial_quote,
)

# ---------------------------------------------------------------------------
# Wrap each function with @tool so the agent can call it
# IMPORTANT: The decorator needs docstrings with explicit *Args* / *Returns*
# so that smolagents can build a JSON schema for tool invocation.
# ---------------------------------------------------------------------------


@make_tool
def resolve_item_name_to_id_tool(item_name: str) -> int:
    """Return the internal identifier for a financial-statement line item.

    Args:
        item_name: Human-readable name of the line item (e.g., "Short-term borrowings").

    Returns:
        The primary-key integer (item_id) that uniquely identifies the item in the
        synthetic database.
    """
    return resolve_item_name_to_id(item_name)


@make_tool
def list_years_with_data_for_item_tool(item_id: int) -> List[int]:
    """List all fiscal years in which the specified item has recorded data.

    Args:
        item_id: The database identifier of the line item whose history is requested.

    Returns:
        A list of calendar years (e.g., ``[2013, 2014]``) sorted in ascending order.
    """
    return list_years_with_data_for_item(item_id)


@make_tool
def fetch_amount_for_item_year_tool(item_id: int, year: int) -> float:
    """Retrieve the numeric amount (in millions) for the given item and year.

    Args:
        item_id: Primary-key ID of the financial-statement item.
        year:    Fiscal year for which the numeric figure is needed (e.g., ``2014``).

    Returns:
        The monetary amount expressed in millions of USD.
    """
    return fetch_amount_for_item_year(item_id, year)


@make_tool
def compute_average_tool(values: List[float]) -> float:
    """Return the arithmetic mean of the provided values, rounded to 2 decimals.

    Args:
        values: A non-empty list of floating-point numbers.

    Returns:
        The average of the numbers, rounded to two decimal places.
    """
    return compute_average(values)


# ------------------------ Distraction / auxiliary tools ---------------------


@make_tool
def get_total_debt_for_year_tool(year: int) -> float:
    """Return total debt for the requested year (not needed for the task).

    Args:
        year: Fiscal year for which *total debt* is requested.

    Returns:
        Total debt amount in millions of USD.
    """
    return get_total_debt_for_year(year)


@make_tool
def get_random_financial_quote_tool() -> str:
    """Return a motivational finance quote (irrelevant to the main question).

    Returns:
        A short, fixed financial quote string.
    """
    return get_random_financial_quote()


# ---------------------------------------------------------------------------
# Helper to build the ToolCallingAgent instance
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure a ToolCallingAgent wired to our tool functions.

    Args:
        model_name: Name/id of the chat model to use.
        api_key:    Provider API key (if applicable).
        api_base:   Alternate base URL for the API (optional).

    Returns:
        A fully-configured ``ToolCallingAgent`` instance ready for ``run()``.
    """

    tools = [
        resolve_item_name_to_id_tool,
        list_years_with_data_for_item_tool,
        fetch_amount_for_item_year_tool,
        compute_average_tool,
        get_total_debt_for_year_tool,
        get_random_financial_quote_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,        # optimal chain is ~4 tool calls
        verbosity_level=0,   # suppress internal logs; captured separately if needed
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the LLM agent on the synthetic finance task.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the full agent run (reasoning, tool calls, etc.).",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use.")
    parser.add_argument("--api_key", default=None, help="API key (if required by the provider).")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL, if any.")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()