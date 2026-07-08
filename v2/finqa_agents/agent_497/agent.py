import argparse
import json
from pathlib import Path
from typing import Optional, List, Tuple, Any

# ---------------------------------------------------------------------------
# smolagents (light-weight agentic framework)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – provided by evaluation image
    raise ImportError(
        "The 'smolagents' package is required. Install via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_asset_categories,
    get_amortisation_years,
    get_amortisation_expense,
    search_credit_facilities,
    get_facility_limits,
    convert_to_millions,
    get_latest_limit_before,
)

# ---------------------------------------------------------------------------
# Wrap each helper with a @tool-decorated wrapper that includes *fully-fledged*
# docstrings so that `smolagents` can derive a JSON schema.  **Every argument**
# must be documented, otherwise the library raises an exception (which we saw
# previously for `get_amortisation_years_tool`).
# ---------------------------------------------------------------------------

@_tool
def list_asset_categories_tool(finite_life_only: bool = True) -> List[Tuple[int, str]]:
    """Return intangible-asset *category_id* values and names.

    Args:
        finite_life_only (bool, optional): When ``True`` (default), only asset
            categories flagged as *finite-lived* are returned.  Set to ``False``
            to retrieve *all* categories.

    Returns:
        List[Tuple[int, str]]: A list of ``(category_id, name)`` tuples ordered
            by ``category_id``.
    """
    return list_asset_categories(finite_life_only)


@_tool
def get_amortisation_years_tool(category_id: int) -> List[int]:
    """List fiscal years that have an amortisation expense recorded for an asset category.

    Args:
        category_id (int): The identifier of the intangible-asset category as
            returned by :pyfunc:`list_asset_categories_tool`.

    Returns:
        List[int]: A sorted list of fiscal years (e.g., ``[2010, 2011, ...]``)
            for which an amortisation figure is present in the database.
    """
    return get_amortisation_years(category_id)


@_tool
def get_amortisation_expense_tool(category_id: int, year: int) -> float:
    """Return the amortisation expense (USD *millions*) for a given category and year.

    Args:
        category_id (int): Asset-category identifier.
        year (int): Fiscal year (e.g., ``2010``).

    Returns:
        float: Amortisation expense expressed in **millions of USD**.
    """
    return get_amortisation_expense(category_id, year)


@_tool
def search_credit_facilities_tool(keyword: str) -> List[Tuple[int, str]]:
    """Search credit-facility names that contain a given keyword.

    Args:
        keyword (str): Case-insensitive substring to look for in facility names
            (e.g., ``"revolving"``).

    Returns:
        List[Tuple[int, str]]: Tuples of ``(facility_id, name)`` matching the
        search criterion.
    """
    return search_credit_facilities(keyword)


@_tool
def get_facility_limits_tool(facility_id: int) -> List[Tuple[str, float, str]]:
    """Return every recorded borrowing-limit row for a credit facility.

    Args:
        facility_id (int): Identifier of the credit facility row.

    Returns:
        List[Tuple[str, float, str]]: Each tuple contains
        ``(as_of_date ISO-string, limit_amount, magnitude)`` where *magnitude*
        is either ``"million"`` or ``"billion"``.
    """
    return get_facility_limits(facility_id)


@_tool
def convert_to_millions_tool(amount: float, magnitude: str) -> float:
    """Convert an *(amount, magnitude)* pair into **millions of USD**.

    Args:
        amount (float): Numeric part of the limit (e.g., ``2.5``).
        magnitude (str): Either ``"million"`` or ``"billion"`` (case insensitive).

    Returns:
        float: The *amount* converted so that the unit is millions of USD.
    """
    return convert_to_millions(amount, magnitude)


@_tool
def get_latest_limit_before_tool(facility_id: int, as_of_date_iso: str) -> float:
    """Return the borrowing limit (in millions USD) in force *on or before* a date.

    Args:
        facility_id (int): Credit-facility identifier.
        as_of_date_iso (str): Cut-off date in ISO format ``YYYY-MM-DD``.

    Returns:
        float: Borrowing limit expressed in millions of USD valid on or before
        the specified date.
    """
    return get_latest_limit_before(facility_id, as_of_date_iso)


# ---------------------------------------------------------------------------
# Helper that builds the agent wired to the above tool wrappers.
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    toolset = [
        list_asset_categories_tool,
        get_amortisation_years_tool,
        get_amortisation_expense_tool,
        search_credit_facilities_tool,
        get_facility_limits_tool,
        convert_to_millions_tool,
        get_latest_limit_before_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=10,            # optimal plan needs ~4–5 steps
        return_full_result=True,  # capture full trace for debugging / grading
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple script
    parser = argparse.ArgumentParser(description="Run the BlackRock QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key")
    parser.add_argument("--api_base")
    parser.add_argument("--output", required=True, help="File to write the answer (plain text)")
    parser.add_argument("--output_verbose", required=True, help="File to write verbose JSON trace")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt text
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip(), encoding="utf-8")

    verbose_payload: Any = {
        "output": result.output,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()