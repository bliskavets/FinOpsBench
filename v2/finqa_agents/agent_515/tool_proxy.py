from __future__ import annotations
"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the business-logic helpers implemented in *tools_augmented.py* as
LLM-callable tools for the *smolagents* runtime.  The list ``TOOLS`` is what
`agent_runner.py` imports and passes to the `ToolCallingAgent` constructor.

IMPORTANT – *smolagents* inspects function **signatures AND docstrings**.
Every argument appearing in the signature **must** be documented in the
``Args:`` section of the docstring; otherwise JSON-schema generation fails.
"""

from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# Domain-specific helper functions (already implemented)                     
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_rating_categories,
    list_available_metrics,
    get_exposure_for_rating,
    get_all_metric_exposures_for_rating,
    get_net_exposures_for_year,
    compute_rounded_ratio,
)

# ---------------------------------------------------------------------------
# smolagents decorator                                                       
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool  # type: ignore


@_make_tool
def list_rating_categories_tool() -> List[str]:
    """Return every counter-party rating bucket stored in the database.

    Returns:
        List[str]:
            Each element is the *exact* name of a rating bucket (case
            preserved) such as "aaa/aaa to aa-/aa3".
    """

    return list_rating_categories()


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return the full set of exposure-metric identifiers.

    Returns:
        List[str]:
            Identifiers such as ``"net_exposure"``, ``"avg"``, ``"peak"`` or
            ``"dre"``.
    """

    return list_available_metrics()


@_make_tool
def get_exposure_for_rating_tool(
    rating_category: str, *, year: int, metric_name: str
) -> float:
    """Fetch a single exposure figure (in *millions* of USD).

    Args:
        rating_category (str): Exact name of the rating bucket.
        year (int): Calendar year (e.g. ``2014``).
        metric_name (str): Exposure metric identifier – e.g. ``"net_exposure"``.

    Returns:
        float: Exposure amount in millions of USD.
    """

    return get_exposure_for_rating(rating_category, year, metric_name)


@_make_tool
def get_all_metric_exposures_for_rating_tool(
    rating_category: str, *, year: int
) -> Dict[str, float]:
    """Return *all* exposure metrics for one rating bucket & year.

    Args:
        rating_category (str): Name of the rating bucket whose metrics are
            requested.
        year (int): Calendar year (e.g. ``2014``).

    Returns:
        Dict[str, float]:
            Mapping ``{metric_name: exposure_millions}`` for every metric that
            exists for the requested bucket/year.
    """

    return get_all_metric_exposures_for_rating(rating_category, year)


@_make_tool
def get_net_exposures_for_year_tool(year: int) -> List[Tuple[str, float]]:
    """Return the net exposures for **all** rating buckets for a given year.

    Args:
        year (int): Calendar year (e.g. ``2014``).

    Returns:
        List[Tuple[str, float]]: A list of ``(rating_bucket, net_exposure)``
        tuples sorted by exposure in descending order.
    """

    return get_net_exposures_for_year(year)


@_make_tool
def compute_rounded_ratio_tool(
    numerator: float, *, denominator: float, decimals: int = 1
) -> str:
    """Divide two numbers and round the result.

    Args:
        numerator (float): Dividend.
        denominator (float): Divisor. Raises ``ZeroDivisionError`` if zero.
        decimals (int, optional): Number of decimal places to round to.
            Defaults to ``1``.

    Returns:
        str: Ratio rounded to the requested number of decimal places – e.g.
        ``"1.4"``.
    """

    return compute_rounded_ratio(numerator, denominator, decimals)


# ---------------------------------------------------------------------------
# Aggregated list consumed by *agent_runner.py*                              
# ---------------------------------------------------------------------------
TOOLS = [
    list_rating_categories_tool,
    list_available_metrics_tool,
    get_exposure_for_rating_tool,
    get_all_metric_exposures_for_rating_tool,
    get_net_exposures_for_year_tool,
    compute_rounded_ratio_tool,
]
