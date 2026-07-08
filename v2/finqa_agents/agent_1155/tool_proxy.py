from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the exact same business-logic utilities that live in *tools_augmented.py* but
wrapped with the `@_make_tool` decorator from HuggingFace's *smolagents* so that
`agent_runner.py` can import and use them.

Each wrapper function fulfils the docstring requirements enforced by
*smolagents* (i.e., every argument is documented), otherwise the library will
raise a `DocstringParsingException` when converting the function signature into
a JSON schema for the OpenAI function-calling protocol.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool  # The decorator that converts a plain python fn into a Tool object

# ---------------------------------------------------------------------------
# Import the raw domain-specific functions
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_obligation_ids_by_keyword,
    get_opening_balance_for_year,
    compute_arithmetic_mean,
    # –– supplementary / distraction ––
    list_all_obligation_codes,
    get_inflation_rate_for_year,
    get_total_adjustment_for_year,
)

###############################################################################
# Core, task-relevant tool wrappers
###############################################################################


@_make_tool
def find_obligation_ids_by_keyword_tool(keyword: str) -> List[int]:
    """Return obligation IDs whose description or code contains *keyword*.

    Args:
        keyword: Case-insensitive search term (e.g. "asset retirement").

    Returns:
        A list (possibly empty) of matching ``obligation_id`` integers.
    """

    return find_obligation_ids_by_keyword(keyword)


@_make_tool
def get_opening_balance_for_year_tool(obligation_id: int, fiscal_year: int) -> Optional[float]:
    """Retrieve the January-1 opening balance (in millions USD).

    Args:
        obligation_id: Primary-key of the obligation account to query.
        fiscal_year:   Calendar year whose January-1 balance is requested.

    Returns:
        The balance in *millions* of USD, or ``None`` if no record exists.
    """

    return get_opening_balance_for_year(obligation_id, fiscal_year)


@_make_tool
def compute_arithmetic_mean_tool(value_a: float, value_b: float) -> float:
    """Compute the simple (unweighted) mean of two numeric values.

    Args:
        value_a: First numeric operand.
        value_b: Second numeric operand.

    Returns:
        The arithmetic mean of *value_a* and *value_b*.
    """

    return compute_arithmetic_mean(value_a, value_b)


###############################################################################
# Supplementary / noise tool wrappers – exported for completeness
###############################################################################


@_make_tool
def list_all_obligation_codes_tool() -> List[Tuple[int, str]]:
    """List every obligation account's ``(obligation_id, obligation_code)`` pair.

    Args:
        None

    Returns:
        A list of ``(obligation_id, obligation_code)`` tuples sorted by ID.
    """

    return list_all_obligation_codes()


@_make_tool
def get_inflation_rate_for_year_tool(year: int) -> Optional[float]:
    """Fetch the stored inflation rate (percentage) for a given year.

    Args:
        year: Calendar year whose inflation rate is requested (e.g. ``2003``).

    Returns:
        Inflation rate in percent, or ``None`` if the database has no entry.
    """

    return get_inflation_rate_for_year(year)


@_make_tool
def get_total_adjustment_for_year_tool(obligation_id: int, year: int) -> float:
    """Sum interim adjustment deltas recorded for an obligation within *year*.

    Args:
        obligation_id: Identifier of the obligation account to aggregate.
        year:          Calendar year whose adjustments are being summed.

    Returns:
        Total adjustment amount (positive or negative) in millions of USD.
    """

    return get_total_adjustment_for_year(obligation_id, year)


###############################################################################
# Public list of Tool objects expected by `agent_runner.py`
###############################################################################

TOOLS = [
    # –– core tools ––
    find_obligation_ids_by_keyword_tool,
    get_opening_balance_for_year_tool,
    compute_arithmetic_mean_tool,
    # –– distraction tools ––
    list_all_obligation_codes_tool,
    get_inflation_rate_for_year_tool,
    get_total_adjustment_for_year_tool,
]
