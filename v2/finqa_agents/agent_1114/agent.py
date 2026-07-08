import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents import ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_year_id,
    list_income_categories,
    get_component_amount,
    get_interest_and_dividend_income_by_year_id,
    get_other_expense_net_by_year_id,
    get_total_other_income_and_expense_by_year_id,
    sum_positive_income_components,
    get_all_years,
)

# ==========================================================================
# 1. Wrap every helper with the @tool decorator so smolagents can expose them
#    via the OpenAI tool-calling interface.  Each docstring **must** provide
#    descriptions for *all* parameters to satisfy smolagents’ schema builder.
# ==========================================================================


@_make_tool
def get_year_id_tool(year: int) -> Optional[int]:
    """Return the surrogate database identifier for a fiscal year.

    Args:
        year: Four-digit fiscal year (e.g. ``2010``).

    Returns:
        The internal ``year_id`` used by the database or ``None`` if the year
        is not present.
    """
    return get_year_id(year)


@_make_tool
def list_income_categories_tool(year_id: int) -> List[str]:
    """List every income / expense category recorded for a period.

    Args:
        year_id: Surrogate key obtained from :pyfunc:`get_year_id_tool`.

    Returns:
        Alphabetically sorted list of category names recorded for *year_id*.
    """
    return list_income_categories(year_id)


@_make_tool
def get_component_amount_tool(year_id: int, category_name: str) -> Optional[float]:
    """Fetch the amount (in millions USD) for the specified component.

    Args:
        year_id: Surrogate fiscal-period identifier.
        category_name: Exact (case-insensitive) name of the component to look up.

    Returns:
        The numeric amount (positive or negative) or ``None`` when missing.
    """
    return get_component_amount(year_id, category_name)


@_make_tool
def get_interest_and_dividend_income_by_year_id_tool(year_id: int) -> Optional[float]:
    """Return the *interest & dividend income* figure for a period.

    Args:
        year_id: Surrogate identifier for the fiscal period.

    Returns:
        The "interest and dividend income" amount (millions USD) or ``None`` if absent.
    """
    return get_interest_and_dividend_income_by_year_id(year_id)


@_make_tool
def get_other_expense_net_by_year_id_tool(year_id: int) -> Optional[float]:
    """Return the *other expense, net* amount for a period (usually negative).

    Args:
        year_id: Surrogate identifier for the fiscal period.

    Returns:
        The amount (millions USD) or ``None`` if the data point is absent.
    """
    return get_other_expense_net_by_year_id(year_id)


@_make_tool
def get_total_other_income_and_expense_by_year_id_tool(year_id: int) -> Optional[float]:
    """Return the total of *other income and expense* for a period.

    Args:
        year_id: Surrogate identifier for the fiscal period.

    Returns:
        The total (millions USD) or ``None`` if not stored in the DB.
    """
    return get_total_other_income_and_expense_by_year_id(year_id)


@_make_tool
def sum_positive_income_components_tool(year_id: int) -> float:
    """Sum all *positive* income components for analytical purposes.

    Args:
        year_id: Surrogate identifier for the fiscal period.

    Returns:
        The aggregate of all positive line items (millions USD).  Mostly a
        distraction for this particular task.
    """
    return sum_positive_income_components(year_id)


@_make_tool
def get_all_years_tool() -> List[int]:
    """Return every fiscal year present in the database (ascending order).

    Returns:
        A list of four-digit fiscal years, sorted ascending.
    """
    return get_all_years()


TOOLS = [
    get_year_id_tool,
    list_income_categories_tool,
    get_component_amount_tool,
    get_interest_and_dividend_income_by_year_id_tool,
    get_other_expense_net_by_year_id_tool,
    get_total_other_income_and_expense_by_year_id_tool,
    sum_positive_income_components_tool,
    get_all_years_tool,
]

# ==========================================================================
# 2. Helper to build the ToolCallingAgent
# ==========================================================================

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a fully-configured ToolCallingAgent.

    Args:
        model_name: OpenAI (or OpenAI-compatible) chat-model identifier.
        api_key: API key for the model provider.
        api_base: Optional custom base URL when using a compatible service.

    Returns:
        A configured :class:`ToolCallingAgent` ready for use.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,       # more than enough for this multi-hop task
        verbosity_level=20, # include chain-of-thought & tool calls in logs
        return_full_result=True,
    )

# ==========================================================================
# 3. CLI entry-point
# ==========================================================================

def main() -> None:
    """Run the agent on the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Execute the finance-QA agent on a prompt.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing detailed agent output")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI-compatible base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt ------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run agent --------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer = str(result.output).strip()

    # Convert message objects to strings for safe JSON serialisation
    verbose_payload = {
        "output": result.output,
        "messages": [str(m) for m in result.messages],
    }

    # 3️⃣  Persist results ----------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
