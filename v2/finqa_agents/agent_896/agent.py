import argparse
import json
import os
from pathlib import Path
from typing import List, Tuple, Optional, Union

from smolagents import Tool, ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific *implementation* functions live in tools_augmented.py. We
# only import them here and wrap them with the @tool decorator so that
# smolagents can expose them to the LLM.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_obligation_categories as _list_all_obligation_categories,
    get_obligation_category_id as _get_obligation_category_id,
    get_category_total_for_year as _get_category_total_for_year,
    list_liability_components as _list_liability_components,
    get_component_amount as _get_component_amount,
    calculate_percentage as _calculate_percentage,
    get_market_forecast as _get_market_forecast,
    dump_components_json as _dump_components_json,
)

###############################################################################
#                               TOOL WRAPPERS                                 #
###############################################################################

@_make_tool
def list_all_obligation_categories() -> List[str]:
    """Return the names of **all** obligation categories present in the database.

    Returns:
        A list of strings, each being the exact name of an obligation
        category (e.g. ``"other long-term liabilities"``).
    """
    return _list_all_obligation_categories()


@_make_tool
def get_obligation_category_id(category_name: str) -> int:
    """Translate a human-readable obligation *category* into its internal ID.

    Args:
        category_name: The textual label of the obligation category (for
            example ``"other long-term liabilities"``).

    Returns:
        The integer ``category_id`` that uniquely identifies the category in
        the database.
    """
    return _get_obligation_category_id(category_name)


@_make_tool
def get_category_total_for_year(category_id: int, fiscal_year: int) -> int:
    """Return the **total amount** (in millions USD) for a category/year pair.

    Args:
        category_id: Numeric identifier of the obligation category.
        fiscal_year: Four-digit fiscal year, e.g. ``2013``.

    Returns:
        The total amount (integer, millions of USD) recorded for the category
        in the chosen fiscal year.
    """
    return _get_category_total_for_year(category_id, fiscal_year)


@_make_tool
def list_liability_components(category_id: int, fiscal_year: int) -> List[Tuple[str, int]]:
    """List every component that contributes to a category total in a year.

    Args:
        category_id: Numeric identifier of the obligation category.
        fiscal_year: Four-digit fiscal year, e.g. ``2013``.

    Returns:
        A list of ``(component_name, amount_mil)`` tuples. ``amount_mil`` is an
        integer expressed in *millions* of USD.
    """
    return _list_liability_components(category_id, fiscal_year)


@_make_tool
def get_component_amount(category_id: int, fiscal_year: int, keyword: str) -> int:
    """Return the amount of the *first* component whose name contains *keyword*.

    Args:
        category_id: Numeric identifier of the obligation category.
        fiscal_year: Four-digit fiscal year, e.g. ``2013``.
        keyword: Case-insensitive substring to match inside the component name
            (e.g. ``"pension"``).

    Returns:
        The amount of the matching component (integer, millions of USD).
    """
    return _get_component_amount(category_id, fiscal_year, keyword)


@_make_tool
def calculate_percentage(part: Union[int, float], whole: Union[int, float], precision: int = 1) -> str:
    """Compute ``part / whole`` as a percentage and format it as a string.

    Args:
        part: Numerator of the fraction.
        whole: Denominator of the fraction.
        precision: Number of digits after the decimal point in the resulting
            percentage string.

    Returns:
        A string such as ``"4.1%"``.
    """
    return _calculate_percentage(part, whole, precision)


# -------------------------- Distractor / noise tools -------------------------

@_make_tool
def get_market_forecast(year: int) -> str:
    """Retrieve the textual market forecast for the specified year.

    Args:
        year: Four-digit fiscal year.

    Returns:
        A plain-text analyst forecast (not needed for the main task).
    """
    return _get_market_forecast(year)


@_make_tool
def dump_components_json(category_id: int, fiscal_year: int) -> str:
    """Return the liability components for a category/year in **JSON** format.

    Args:
        category_id: Numeric identifier of the obligation category.
        fiscal_year: Four-digit fiscal year.

    Returns:
        A JSON string mapping component names to their amounts (millions USD).
    """
    return _dump_components_json(category_id, fiscal_year)

###############################################################################
#                           AGENT CONSTRUCTION                                #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a *smolagents* ToolCallingAgent wired up to the above tools.

    Args:
        model_name: Identifier passed to the underlying LLM provider
            (default ``"gpt-3.5-turbo-0613"``).
        api_key: API key for the LLM provider.
        api_base: Optional non-default API base URL.

    Returns:
        A ready-to-use ``ToolCallingAgent`` instance.
    """

    tools: List[Tool] = [
        list_all_obligation_categories,
        get_obligation_category_id,
        get_category_total_for_year,
        list_liability_components,
        get_component_amount,
        calculate_percentage,
        get_market_forecast,       # noise
        dump_components_json,      # noise
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=1,
        return_full_result=True,
    )

###############################################################################
#                                CLI ENTRY                                    #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM-powered agent and save its answer plus the verbose trace."""

    parser = argparse.ArgumentParser(description="Run the contractual-obligations QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer.")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the full agent trace.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use.")
    parser.add_argument("--api_key", default=os.getenv("OPENAI_API_KEY"), help="OpenAI API key.")
    parser.add_argument("--api_base", default=None, help="Optional non-default OpenAI base URL.")
    args = parser.parse_args()

    # 1️⃣  Load system prompt -------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent --------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist results ----------------------------------------------------
    Path(args.output).write_text(result.output.strip())

    trace_payload = {
        "output": result.output,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(trace_payload, indent=2))


if __name__ == "__main__":
    main()