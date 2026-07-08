from __future__ import annotations

"""tool_proxy.py – expose helpers from tools_augmented.py as *smolagents* tools.

The agent_runner.py script imports the symbol `TOOLS` from this module and
passes it straight to *smolagents* `ToolCallingAgent`. Therefore we simply
wrap every public helper in tools_augmented.py with the @_make_tool decorator
(as required by HuggingFace *smolagents*) and then list the decorated
functions inside the `TOOLS` list.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the underlying helper functions that actually talk to the SQLite DB
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_entities,
    find_company_ids_by_keyword,
    get_company_name,
    list_all_date_codes,
    get_date_id,
    get_cumulative_return,
    compute_absolute_difference,
    get_index_components,
    get_random_financial_headline,
)

# ---------------------------------------------------------------------------
# Thin wrappers – their sole purpose is to satisfy smolagents' docstring →
# JSON-schema extraction.  We do *not* add any extra logic here.
# ---------------------------------------------------------------------------


@_make_tool
def list_all_entities_tool() -> List[str]:  # noqa: D401
    """Return the names of every company or index stored in the database.

    Args:
    Returns:
        List[str]: Alphabetically-sorted names of all stored entities.
    """

    return list_all_entities()


@_make_tool
def find_company_ids_by_keyword_tool(keyword: str) -> List[int]:
    """Return internal IDs for entities whose *name* contains `keyword` (case-insensitive).

    Args:
        keyword: Substring to search for.
    Returns:
        List[int]: Matching entity IDs (may be empty).
    """

    return find_company_ids_by_keyword(keyword)


@_make_tool
def get_company_name_tool(company_id: int) -> str:
    """Resolve the canonical stored name for a given `company_id`.

    Args:
        company_id: Internal numeric ID.
    Returns:
        str: Canonical lower-cased name.
    """

    return get_company_name(company_id)


@_make_tool
def list_all_date_codes_tool() -> List[str]:
    """Return every available date code (e.g., "12/07") sorted chronologically.

    Args:
    Returns:
        List[str]: All date codes in ascending chronological order.
    """

    return list_all_date_codes()


@_make_tool
def get_date_id_tool(date_code: str) -> int:
    """Return the internal `date_dimension.id` corresponding to `date_code`.

    Args:
        date_code: Code such as "12/07".
    Returns:
        int: Internal ID.
    """

    return get_date_id(date_code)


@_make_tool
def get_cumulative_return_tool(company_id: int, date_id: int) -> float:
    """Fetch the cumulative total return for `(company_id, date_id)`.

    Args:
        company_id: Internal entity ID.
        date_id:    Internal date ID.
    Returns:
        float: Cumulative return rounded to two decimals.
    """

    return get_cumulative_return(company_id, date_id)


@_make_tool
def compute_absolute_difference_tool(a: float, b: float, decimals: int = 2) -> float:
    """Return |a − b| rounded to `decimals` decimal places.

    Args:
        a: First value.
        b: Second value.
        decimals: Precision (default 2).
    Returns:
        float: Absolute difference.
    """

    return compute_absolute_difference(a, b, decimals)


# ----------------------- Optional / distraction tools -----------------------


@_make_tool
def get_index_components_tool(index_name_keyword: str) -> List[str]:
    """Return company names that make up an index containing `index_name_keyword`.

    Primarily a distractor – not needed for the core task.

    Args:
        index_name_keyword: Substring of the index name.
    Returns:
        List[str]: Component company names.
    """

    return get_index_components(index_name_keyword)


@_make_tool
def get_random_financial_headline_tool(keyword: str) -> str:
    """Return a random financial-news headline containing the given keyword.

    This tool is included mainly as a distractor and is *not* required for
    solving the primary task.

    Args:
        keyword: Substring that must appear within the headline text.
    Returns:
        str: A random headline string, or a fallback message if none found.
    """

    return get_random_financial_headline(keyword)


# ---------------------------------------------------------------------------
# Expose the list that agent_runner.py expects
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_entities_tool,
    find_company_ids_by_keyword_tool,
    get_company_name_tool,
    list_all_date_codes_tool,
    get_date_id_tool,
    get_cumulative_return_tool,
    compute_absolute_difference_tool,
    get_index_components_tool,
    get_random_financial_headline_tool,
]
