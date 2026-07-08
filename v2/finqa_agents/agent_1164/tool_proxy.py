from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the domain-specific helpers found in *tools_augmented.py* as
*smolagents* compatible tools so that they can be called by the LLM agent that
`agent_runner.py` builds.

Every wrapper below:
• Imports the underlying Python helper from tools_augmented.py.
• Is decorated with ``@_make_tool`` so *smolagents* can discover it and build
  the correct JSON schema for tool calls.
• Contains a fully-specified docstring (Google-style) so that argument / return
  types are unambiguous for the automatic schema generator.

At the bottom of the file a list called ``TOOLS`` collects the wrapped
functions.  `agent_runner.py` simply imports this list and feeds it to the
``ToolCallingAgent`` – nothing else is required.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Bring in the raw helpers from the augmented toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    list_reorg_categories_for_year,
    get_total_charges,
    get_total_credits,
    get_net_reorg_amount,
    compute_percentage_change,
    percentage_change_for_category,
    get_categories_sorted_by_net,
)

###############################################################################
# Wrapper layer – each helper is exposed as a SmolAgents *tool*               #
###############################################################################


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return every fiscal year present in the synthetic finance database.

    Args:
        None

    Returns:
        A list of integers sorted in ascending order, e.g. ``[2011, 2012, 2013, 2014]``.
    """

    return list_available_years()


@_make_tool
def list_reorg_categories_for_year_tool(year: int) -> List[str]:
    """List every reorganisation-item category that has data for ``year``.

    Args:
        year: Fiscal year to inspect (e.g. ``2013``).

    Returns:
        A list with the exact category names (case-preserved) that have either
        charges *or* credits recorded for the given fiscal year.
    """

    return list_reorg_categories_for_year(year)


@_make_tool
def get_total_charges_tool(year: int, category_exact_name: str) -> float:
    """Return the gross *charges* booked for ``category_exact_name`` in ``year``.

    Args:
        year: Fiscal year (e.g. ``2013``).
        category_exact_name: Exact text label of the category as stored in the DB.

    Returns:
        Total charges (positive float, millions of USD).  ``0.0`` if no entry
        exists for that pair.
    """

    return get_total_charges(year, category_exact_name)


@_make_tool
def get_total_credits_tool(year: int, category_exact_name: str) -> float:
    """Return the gross *credits* (offsets) for ``category_exact_name`` in ``year``.

    Args:
        year: Fiscal year (e.g. ``2012``).
        category_exact_name: Exact DB label.

    Returns:
        Credits amount (positive float, millions of USD).  ``0.0`` if none recorded.
    """

    return get_total_credits(year, category_exact_name)


@_make_tool
def get_net_reorg_amount_tool(year: int, category_exact_name: str) -> float:
    """Return net reorganisation amount for the given (year, category) pair.

    Net = charges − credits.

    Args:
        year: Fiscal year.
        category_exact_name: Exact DB label.

    Returns:
        Net amount (float, millions of USD).  Positive = net charge; negative = net credit.
    """

    return get_net_reorg_amount(year, category_exact_name)


@_make_tool
def compute_percentage_change_tool(new_val: float, old_val: float, precision: int = 1) -> str:
    """Compute and format the percentage change from ``old_val`` ➜ ``new_val``.

    Args:
        new_val: The newer value (numerator).
        old_val: The reference / older value (denominator).
        precision: Number of decimal places in the output string (default ``1``).

    Returns:
        A string like ``"-83.6%"`` (leading plus sign stripped for positives).
    """

    return compute_percentage_change(new_val, old_val, precision)


@_make_tool
def percentage_change_for_category_tool(
    category_exact_name: str,
    year_new: int,
    year_old: int,
    precision: int = 1,
) -> str:
    """Convenience wrapper: percentage change for a category between two years.

    Internally calls ``get_net_reorg_amount`` for each year and then
    ``compute_percentage_change``.

    Args:
        category_exact_name: Exact DB label of the category.
        year_new: The later year.
        year_old: The earlier year.
        precision: Decimal precision for the formatted output (default ``1``).

    Returns:
        Percentage change formatted as a string with a percent sign.
    """

    return percentage_change_for_category(category_exact_name, year_new, year_old, precision)


@_make_tool
def get_categories_sorted_by_net_tool(
    year: int,
    *,
    descending: bool = True,
    limit: Optional[int] = None,
) -> List[Tuple[str, float]]:
    """Return categories along with their net amounts for ``year``.

    Args:
        year: Fiscal year to inspect.
        descending: If ``True`` (default) sorts from highest to lowest net amount.
        limit: Optional maximum number of rows to return.

    Returns:
        A list of tuples ``(category_name, net_amount)`` sorted per the chosen direction.
    """

    return get_categories_sorted_by_net(year, descending=descending, limit=limit)


###############################################################################
# Public export expected by *agent_runner.py*                                #
###############################################################################

TOOLS = [
    list_available_years_tool,
    list_reorg_categories_for_year_tool,
    get_total_charges_tool,
    get_total_credits_tool,
    get_net_reorg_amount_tool,
    compute_percentage_change_tool,
    percentage_change_for_category_tool,
    get_categories_sorted_by_net_tool,
]