from __future__ import annotations

"""tool_proxy.py – smolagents-compatible wrappers around the augmented
synthetic-finance helper functions.

The *agent_runner.py* script expects to `import TOOLS` from this file.  Each
entry in `TOOLS` must therefore be an **already decorated** smolagents.Tool –
i.e. a normal Python callable that has been wrapped with
`smolagents.tools.tool` so that the agent can invoke it via the OpenAI tool
calling interface.

We simply re-export the core helpers found in `tools_augmented.py` under names
that end in `_tool`.  Every docstring is written so that *smolagents* can pull
parameter metadata and build the JSON schema automatically.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-level implementation functions (the real logic lives here)
# ---------------------------------------------------------------------------
import tools_augmented as _db

###############################################################################
#                             TOOL DEFINITIONS                                #
###############################################################################

@_make_tool
def find_category_id_tool(category_name: str) -> int:  # noqa: D401
    """Return the internal identifier for a financial *category*.

    Args:
        category_name: Exact name of the category (case-insensitive), for
            example "Reorganisation items".

    Returns:
        Integer ID used internally by the database for the requested category.
    """

    return _db.find_category_id(category_name)


@_make_tool
def list_categories_tool() -> List[str]:  # noqa: D401
    """List all high-level financial categories stored in the database.

    Returns:
        Alphabetically sorted list of category names.
    """

    return _db.list_categories()


@_make_tool
def get_category_total_by_id_tool(category_id: int, fiscal_year: int) -> float:  # noqa: D401
    """Fetch the subtotal (in millions USD) for a *category* in a given year.

    Args:
        category_id: Numerical ID of the category (see `find_category_id_tool`).
        fiscal_year: Four-digit year (e.g. 2013).

    Returns:
        Monetary subtotal expressed in millions of USD.
    """

    return _db.get_category_total_by_id(category_id, fiscal_year)


@_make_tool
def find_line_item_id_tool(item_name: str) -> int:  # noqa: D401
    """Return the internal identifier of a specific disclosure *line item*.

    Args:
        item_name: The wording of the line item as it appears in the filing
            (case-insensitive), e.g. "labor-related deemed claim".

    Returns:
        Integer ID for the requested line item.
    """

    return _db.find_line_item_id(item_name)


@_make_tool
def list_line_items_in_category_tool(category_name: str) -> List[str]:  # noqa: D401
    """Enumerate all line items that belong to a given *category*.

    Args:
        category_name: Name of the category (case-insensitive).

    Returns:
        Alphabetically sorted list of line-item names.
    """

    return _db.list_line_items_in_category(category_name)


@_make_tool
def get_item_amount_by_id_tool(item_id: int, fiscal_year: int) -> float:  # noqa: D401
    """Retrieve the amount (in millions USD) booked for a line item in a year.

    Args:
        item_id: Numerical ID of the line item (see `find_line_item_id_tool`).
        fiscal_year: Four-digit fiscal year (e.g. 2013).

    Returns:
        Monetary amount in millions of USD.
    """

    return _db.get_item_amount_by_id(item_id, fiscal_year)


# ---------------------------------------------------------------------------
# Noise / distraction tools – present in the schema but not needed to solve
# the benchmark question.                                                    #
# ---------------------------------------------------------------------------

@_make_tool
def get_fx_rate_tool(currency_code: str) -> float:  # noqa: D401
    """Return the year-end FX rate (local-currency per USD) for a currency.

    Args:
        currency_code: Three-letter ISO code, e.g. "EUR".

    Returns:
        Units of local currency per one USD at year-end.
    """

    return _db.get_fx_rate(currency_code)


@_make_tool
def list_currencies_tool() -> List[str]:  # noqa: D401
    """List all ISO currency codes stored in the FX-rate table.

    Returns:
        Alphabetically sorted list of currency codes.
    """

    return _db.list_currencies()

###############################################################################
# Public registry expected by `agent_runner.py`                               #
###############################################################################

TOOLS = [
    find_category_id_tool,
    list_categories_tool,
    get_category_total_by_id_tool,
    find_line_item_id_tool,
    list_line_items_in_category_tool,
    get_item_amount_by_id_tool,
    get_fx_rate_tool,
    list_currencies_tool,
]
