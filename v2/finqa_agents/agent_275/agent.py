import argparse
import json
import os
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents ------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – the package is expected in the eval env
    raise ImportError(
        "The 'smolagents' python package is required but is not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Import the domain-specific logic we exposed in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_investment_categories,
    list_snapshot_dates,
    get_balance_on_date,
    get_first_and_last_dates_for_year,
    compute_percentage_change,
    get_average_balance_for_year,
    get_random_finance_tip,
)

###############################################################################
# Tool wrappers – each decorated function *must* include an explicit           #
# return-type annotation so smolagents can derive a JSON schema.               #
###############################################################################


@_make_tool
def list_investment_categories_tool() -> list[str]:
    """Return every investment category name stored in the internal database.

    Returns:
        A list of category names (e.g., ["level 1", "level 2", "level 3" …]).
    """

    return list_investment_categories()


@_make_tool
def list_snapshot_dates_tool(category: str) -> list[str]:
    """List all snapshot dates for a particular investment category.

    Args:
        category: The investment category whose dates you want to inspect
                   (e.g., "level 3").

    Returns:
        A chronologically sorted list of ISO dates (YYYY-MM-DD strings).
    """

    return list_snapshot_dates(category)


@_make_tool
def get_balance_on_date_tool(category: str, date: str) -> float:
    """Retrieve the balance for *category* on a specific calendar date.

    Args:
        category: The investment category to query (e.g., "level 3").
        date:     ISO-formatted date string, e.g., "2018-12-31".

    Returns:
        The numeric balance for the given category on that date.
    """

    return get_balance_on_date(category, date)


@_make_tool
def get_first_and_last_dates_for_year_tool(category: str, year: int) -> tuple[str, str]:
    """Return the earliest and latest snapshot dates for *category* in *year*.

    Args:
        category: Investment category name (e.g., "level 3").
        year:     Four-digit calendar year (e.g., 2018).

    Returns:
        A tuple ``(first_date, last_date)`` with ISO-formatted strings.
    """

    return get_first_and_last_dates_for_year(category, year)


@_make_tool
def compute_percentage_change_tool(start_balance: float, end_balance: float) -> float:
    """Compute the percentage change from *start_balance* to *end_balance*.

    Args:
        start_balance: The opening balance.
        end_balance:   The ending balance.

    Returns:
        Percentage change expressed as a float (negative ⇒ decrease).
    """

    return compute_percentage_change(start_balance, end_balance)

###############################################################################
# Distraction / supplementary tools – present but *not* required for the       #
# optimal reasoning chain.                                                     #
###############################################################################


@_make_tool
def get_average_balance_for_year_tool(category: str, year: int) -> float:
    """Return the average balance for *category* during an entire year.

    Args:
        category: Investment category name.
        year:     Four-digit calendar year.

    Returns:
        The arithmetic mean of all monthly balances for that category-year.
    """

    return get_average_balance_for_year(category, year)


@_make_tool
def get_random_finance_tip_tool() -> str:
    """Return a random, unrelated finance tip – purely for distraction."""

    return get_random_finance_tip()


# ---------------------------------------------------------------------------
# Helper to instantiate the ToolCallingAgent wired up with our tools
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a ToolCallingAgent with our public tool set."""

    tool_funcs = [
        list_investment_categories_tool,
        list_snapshot_dates_tool,
        get_balance_on_date_tool,
        get_first_and_last_dates_for_year_tool,
        compute_percentage_change_tool,
        get_average_balance_for_year_tool,
        get_random_finance_tip_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(tools=tool_funcs, model=model, max_steps=12, return_full_result=True)


# ---------------------------------------------------------------------------
# Command-line interface
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent on the synthetic finance scenario and store results."""

    parser = argparse.ArgumentParser(description="Run the LLM agent on the synthetic finance scenario.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be saved")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store the full agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=os.getenv("OPENAI_API_KEY"), help="OpenAI API key (or env var)")
    parser.add_argument("--api_base", default=None, help="Optional alternate OpenAI base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build the agent and invoke it
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist results
    answer_str = result.output.strip()
    Path(args.output).write_text(answer_str, encoding="utf-8")

    trace_json = {
        "answer": answer_str,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(trace_json, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
