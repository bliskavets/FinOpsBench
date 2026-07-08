from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the business-logic helpers defined in *tools_augmented.py* as
LLM-callable tools for the *smolagents* framework.  The agent_runner.py
script imports the ``TOOLS`` list from this module, therefore we wrap each
function with the ``@tool`` decorator (aliased here as ``_make_tool``) and
export the decorated callables inside that list.
"""

from typing import Dict, List  # noqa: F401  – used in type hints / docstrings

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    fetch_quarterly_revenue,
    aggregate_revenue,
    compute_percentage,
    list_business_segments,
    fetch_fx_rate,
)

###############################################################################
# 1️⃣  Core tools required to solve the task
###############################################################################


@_make_tool
def fetch_quarterly_revenue_tool(segment_name: str, year: int) -> Dict[int, float]:
    """Retrieve quarterly revenue for a business segment.

    Args:
        segment_name: Name of the segment (e.g. "treasury services"). Case-insensitive.
        year: Four-digit fiscal year (e.g. 2003).

    Returns:
        Mapping ``{quarter: revenue_mln}`` where *quarter* ranges from **1** to **4** and the
        values are revenue figures in USD **millions**.
    """
    return fetch_quarterly_revenue(segment_name, year)


@_make_tool
def aggregate_revenue_tool(quarterly_data: Dict[int, float]) -> float:  # noqa: D401
    """Sum quarterly revenue values into a single annual figure.

    Args:
        quarterly_data: The mapping produced by ``fetch_quarterly_revenue_tool``.

    Returns:
        Annual revenue in USD millions (float).
    """
    return aggregate_revenue(quarterly_data)


@_make_tool
def compute_percentage_tool(part_value: float, whole_value: float, decimals: int = 1) -> str:  # noqa: D401
    """Compute *part_value* as a percentage of *whole_value*.

    Args:
        part_value: Numerator of the percentage calculation.
        whole_value: Denominator of the percentage calculation.
        decimals: Number of decimal places to round the result (default **1**).

    Returns:
        String such as ``"48.3%"`` containing the formatted percentage.
    """
    return compute_percentage(part_value, whole_value, decimals)

###############################################################################
# 2️⃣  Supplementary / exploration tools (not strictly necessary for answer)
###############################################################################


@_make_tool
def list_business_segments_tool(year: int | None = None) -> List[str]:  # noqa: D401
    """List individual *business* segments available in the dataset.

    Args:
        year: Optional fiscal year to filter the list (e.g. 2003).  If omitted, all
            years are considered.

    Returns:
        A list of segment names (strings).
    """
    return list_business_segments(year)


@_make_tool
def fetch_fx_rate_tool(currency: str, year: int) -> float:  # noqa: D401
    """Fetch the average FX rate of *currency* to USD for a given year.

    This is a distraction tool and is *not* required to solve the headline
    revenue-percentage question but is included for realism.

    Args:
        currency: ISO 4217 currency code (e.g. "EUR").
        year: Four-digit fiscal year.

    Returns:
        Average FX rate (units: currency per USD).
    """
    return fetch_fx_rate(currency, year)

###############################################################################
# 3️⃣  Export list expected by agent_runner.py
###############################################################################

TOOLS = [
    fetch_quarterly_revenue_tool,
    aggregate_revenue_tool,
    compute_percentage_tool,
    list_business_segments_tool,
    fetch_fx_rate_tool,
]
