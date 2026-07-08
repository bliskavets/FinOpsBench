from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the exact same high-level helper functions defined in *tools_augmented.py*
so that they can be invoked by a HuggingFace *smolagents* `ToolCallingAgent`.

The *agent_runner.py* script simply does:

    from tool_proxy import TOOLS

Hence this file must:
1.  Ensure the synthetic SQLite database exists (create it on-the-fly if missing).
2.  Wrap every public helper in *tools_augmented.py* with the
    `@smolagents.tools.tool` decorator so that smolagents can auto-generate the
    JSON schemas required for structured tool calling.
3.  Publish a `TOOLS` list containing **all** wrapped tool objects, in the order
    that seems most useful (but any order is technically fine).
"""

import os
from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# 1️⃣  Make sure the database exists so that the wrapped helpers work without
#     throwing sqlite3 errors at first call.  The generator is idempotent.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import create_database, DEFAULT_DB_PATH

if not os.path.exists(DEFAULT_DB_PATH):
    create_database(DEFAULT_DB_PATH)

# ---------------------------------------------------------------------------
# 2️⃣  Import the underlying business-logic helpers that live in
#     *tools_augmented.py*.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_categories,
    search_categories,
    get_category_id,
    list_reporting_periods,
    get_amount_due,
    get_total_obligations,
    format_percentage,
    list_categories_by_sector,
    get_random_noise_obligation,
)

# ---------------------------------------------------------------------------
# 3️⃣  Wrap each helper with the smolagents decorator so that the LLM can call
#     it.  The docstrings are kept concise but informative; smolagents parses
#     them to build parameter schemas automatically.
# ---------------------------------------------------------------------------

@_make_tool
def list_all_categories_tool() -> List[str]:
    """Return the names of every obligation category stored in the database."""

    return list_all_categories()


@_make_tool
def search_categories_tool(keyword: str) -> List[str]:
    """Perform a case-insensitive substring search on obligation-category names.

    Args:
        keyword: A fragment of the category name to search for (e.g. "property").
    Returns:
        Alphabetically-sorted list of matching category names.
    """

    return search_categories(keyword)


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Translate a human-readable category name into its numeric identifier.

    Args:
        category_name: Exact category label.
    Returns:
        Primary-key integer id.
    """

    return get_category_id(category_name)


@_make_tool
def list_reporting_periods_tool() -> List[str]:
    """List the canonical time-bucket labels defined in the database."""

    return list_reporting_periods()


@_make_tool
def get_amount_due_tool(category_id: int, period_label: str) -> float:
    """Fetch the monetary amount scheduled for a particular obligation slice.

    Args:
        category_id: Numeric id of the obligation category.
        period_label: Time-bucket label (e.g. "Less than 1 year").
    Returns:
        Amount due (float, millions of dollars).
    """

    return get_amount_due(category_id, period_label)


@_make_tool
def get_total_obligations_tool(category_id: int) -> float:
    """Return the aggregate contractual-obligation amount for a category.

    Args:
        category_id: Numeric id of the obligation category.
    Returns:
        Total amount across all periods (float).
    """

    return get_total_obligations(category_id)


@_make_tool
def format_percentage_tool(part: float, whole: float, decimals: int = 1) -> str:
    """Format part/whole as a percentage string.

    Args:
        part: Numerator of the percentage.
        whole: Denominator of the percentage.
        decimals: Number of decimal places (default 1).
    Returns:
        Percentage string with trailing "%" sign.
    """

    return format_percentage(part, whole, decimals)


@_make_tool
def list_categories_by_sector_tool(sector_name: str) -> List[str]:
    """Return all obligation categories that belong to a given business sector.

    Args:
        sector_name: Sector label (e.g. "Insurance").
    Returns:
        Alphabetically-sorted list of category names.
    """

    return list_categories_by_sector(sector_name)


@_make_tool
def get_random_noise_obligation_tool() -> Tuple[str, str, float]:
    """Fetch a random (category_name, period_label, amount) triple from noise rows."""

    return get_random_noise_obligation()

# ---------------------------------------------------------------------------
# 4️⃣  Public constant – the list that *agent_runner.py* imports.
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_categories_tool,
    search_categories_tool,
    get_category_id_tool,
    list_reporting_periods_tool,
    get_amount_due_tool,
    get_total_obligations_tool,
    format_percentage_tool,
    list_categories_by_sector_tool,
    get_random_noise_obligation_tool,
]