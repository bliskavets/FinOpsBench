import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

from smolagents import ToolCallingAgent
from smolagents.models import OpenAIModel  # type: ignore
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific tool functions (imported from our *augmented* toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_categories,
    list_items_in_category,
    search_items_by_keyword,
    get_years_for_item,
    get_amount_for_item_year,
    get_amounts_for_item_between_years,
    convert_thousands_to_units,
)

###############################################################################
#                          Tool-wrapper definitions                           #
###############################################################################


@_make_tool
def list_all_categories_tool() -> List[str]:
    """Return every high-level financial-statement category present.

    Returns:
        List[str]: Alphabetically sorted category names (e.g., ``["Intangible Assets", "Liabilities", ...]``).
    """

    return list_all_categories()


@_make_tool
def list_items_in_category_tool(category_name: str) -> List[str]:
    """List all items that belong to the supplied *category_name*.

    Args:
        category_name (str): Exact name of the category as provided by
            :pyfunc:`list_all_categories_tool` – e.g., ``"Intangible Assets"``.

    Returns:
        List[str]: Every item name that sits under the given category, sorted
            alphabetically.
    """

    return list_items_in_category(category_name)


@_make_tool
def search_items_by_keyword_tool(keyword: str) -> List[str]:
    """Case-insensitive search over *item* names.

    Args:
        keyword (str): Sub-string to match inside item names (e.g., ``"translation"``).

    Returns:
        List[str]: Matching item names ordered alphabetically.
    """

    return search_items_by_keyword(keyword)


@_make_tool
def get_years_for_item_tool(item_name: str) -> List[int]:
    """Return fiscal years that contain a recorded amount for *item_name*.

    Args:
        item_name (str): Exact item name as stored in the database (for
            instance, ``"foreign currency translation adjustment"``).

    Returns:
        List[int]: Sorted list of fiscal years (e.g., ``[2012, 2013, 2014]``).
    """

    return get_years_for_item(item_name)


@_make_tool
def get_amount_for_item_year_tool(item_name: str, year: int) -> Optional[int]:
    """Fetch the amount (in *thousands*) for (*item_name*, *year*).

    Args:
        item_name (str): Item whose amount is requested.
        year (int): Fiscal year of interest (e.g., ``2013``).

    Returns:
        Optional[int]: Amount expressed in thousands of USD.  ``None`` if no
            record exists.
    """

    return get_amount_for_item_year(item_name, year)


@_make_tool
def get_amounts_for_item_between_years_tool(
    item_name: str, start_year: int, end_year: int
) -> List[Tuple[int, int]]:
    """Return *(year, amount_thousands)* for an inclusive fiscal-year span.

    Args:
        item_name (str): Target item name.
        start_year (int): First fiscal year in the range.
        end_year (int): Last fiscal year in the range (inclusive).

    Returns:
        List[Tuple[int, int]]: Tuples of ``(year, amount_thousands)`` sorted by
            year ascending.
    """

    return get_amounts_for_item_between_years(item_name, start_year, end_year)


@_make_tool
def convert_thousands_to_units_tool(amount_thousands: int) -> int:
    """Convert an amount expressed in *thousands* to single-unit dollars.

    Args:
        amount_thousands (int): Monetary value in thousands (e.g., ``-26_074``).

    Returns:
        int: Same monetary value in regular units (e.g., ``-26_074_000``).
    """

    return convert_thousands_to_units(amount_thousands)


###############################################################################
#                       Build the tool-calling agent                          #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a :class:`smolagents.ToolCallingAgent` wired to our wrappers."""

    tools = [
        list_all_categories_tool,
        list_items_in_category_tool,
        search_items_by_keyword_tool,
        get_years_for_item_tool,
        get_amount_for_item_year_tool,
        get_amounts_for_item_between_years_tool,
        convert_thousands_to_units_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        return_full_result=True,
    )


###############################################################################
#                                 CLI entry-point                             #
###############################################################################

def main() -> None:  # noqa: D401 – simple imperative style
    """Run the agent, persist the short answer and the verbose reasoning trace."""

    parser = argparse.ArgumentParser(description="Run the QA agent over the synthetic finance DB.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to capture the agent's full reasoning & tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key (if applicable)")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist short answer
    Path(args.output).write_text(result.output.strip())

    # 4️⃣  Persist verbose trace (safe JSON-serialisation)
    try:
        json.dumps(result.messages)  # test serialisability
        messages_serialisable = result.messages
    except TypeError:
        messages_serialisable = [str(m) for m in result.messages]

    verbose_payload = {"output": result.output, "messages": messages_serialisable}
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
