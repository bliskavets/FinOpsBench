from __future__ import annotations

"""tool_proxy.py – Thin adapter that exposes the public helpers from
``tools_augmented.py`` to HuggingFace *smolagents*.

Each wrapper is decorated with ``@_make_tool`` so that *smolagents* can turn
it into a Tool object.  The docstrings follow the Google-style convention that
*smolagents* expects – every argument and return value is explicitly
documented.  No business logic is implemented here; the wrappers merely call
through to the underlying functions.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_year_id,
    get_category_id,
    get_hedge_value_millions,
    sum_numbers,
    percentage,
    list_categories_by_portfolio_group,
    get_total_counterparty_exposure,
    get_random_hedge_adjustment,
)

###############################################################################
# Core tools – required for the main financial-analysis task
###############################################################################


@_make_tool
def get_year_id_tool(fiscal_year: int) -> int:  # noqa: D401
    """Return the internal primary-key for a fiscal year.

    Args:
        fiscal_year: Four-digit calendar year (e.g. ``2013``).

    Returns:
        The integer identifier used as primary-key in ``reporting_years``.
    """

    return get_year_id(fiscal_year)


@_make_tool
def get_category_id_tool(category_name: str) -> int:  # noqa: D401
    """Return the internal primary-key for a hedge category.

    Args:
        category_name: Full textual name of the hedge category (case-insensitive),
            e.g. ``"cva and hedges of cva"``.

    Returns:
        The integer identifier from the ``hedge_categories`` table.
    """

    return get_category_id(category_name)


@_make_tool
def get_hedge_value_millions_tool(year_id: int, category_id: int) -> float:  # noqa: D401
    """Fetch the hedge gain / loss (in millions of USD) for the given IDs.

    Args:
        year_id: Primary-key obtained from :pyfunc:`get_year_id_tool`.
        category_id: Primary-key obtained from :pyfunc:`get_category_id_tool`.

    Returns:
        The hedge value expressed in *millions* of USD.  Negative numbers
        denote losses; positive numbers denote gains.
    """

    return get_hedge_value_millions(year_id, category_id)


@_make_tool
def sum_numbers_tool(numbers: List[float]) -> float:  # noqa: D401
    """Return the arithmetic sum of the supplied numbers.

    Args:
        numbers: A list of floats to add together.

    Returns:
        The numeric sum of *numbers*.
    """

    return sum_numbers(numbers)


@_make_tool
def percentage_tool(part: float, whole: float, absolute: bool = True) -> float:  # noqa: D401
    """Compute what percentage *part* represents of *whole*.

    Args:
        part: Numerator in the percentage calculation.
        whole: Denominator in the percentage calculation.
        absolute: If ``True`` (default) the calculation uses absolute values
            of *part* and *whole*, thereby ignoring their signs – useful when
            dealing with gains (positive) and losses (negative).

    Returns:
        The percentage value as a float (e.g. ``48.0`` for *48%*).
    """

    return percentage(part, whole, absolute)

###############################################################################
# Supplementary / distraction tools – exposed for completeness
###############################################################################


@_make_tool
def list_categories_by_portfolio_group_tool(group: str) -> List[str]:  # noqa: D401
    """List hedge categories belonging to a given portfolio group.

    Args:
        group: Portfolio-group label – one of ``"credit"``, ``"market"`` or
            ``"operational"``.

    Returns:
        A list of hedge category names that fall under *group*.
    """

    return list_categories_by_portfolio_group(group)


@_make_tool
def get_total_counterparty_exposure_tool() -> float:  # noqa: D401
    """Return aggregate exposure across all counterparties (decoy info).

    Args:
        None

    Returns:
        The total exposure in millions of USD.
    """

    return get_total_counterparty_exposure()


@_make_tool
def get_random_hedge_adjustment_tool(value_id: int) -> float:  # noqa: D401
    """Return a random accounting adjustment for a hedge value.

    Args:
        value_id: Primary-key from the ``hedge_values`` table.

    Returns:
        A random adjustment amount in millions of USD – included only as a
        distraction; not relevant to the core task.
    """

    return get_random_hedge_adjustment(value_id)

###############################################################################
# Registry exported for agent_runner.py
###############################################################################

TOOLS = [
    get_year_id_tool,
    get_category_id_tool,
    get_hedge_value_millions_tool,
    sum_numbers_tool,
    percentage_tool,
    list_categories_by_portfolio_group_tool,
    get_total_counterparty_exposure_tool,
    get_random_hedge_adjustment_tool,
]
