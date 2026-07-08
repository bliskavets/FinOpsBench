from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Make the helper functions defined in *tools_augmented.py* available to
HuggingFace's *smolagents* runtime.  Each helper is wrapped with the
``@_make_tool`` decorator that turns a normal Python function into an
OpenAI-function-callable *Tool* object.  All such objects are collected in the
public ``TOOLS`` list imported by *agent_runner.py*.

IMPORTANT:  *smolagents* automatically inspects a tool’s docstring in order to
build a JSON schema for Function-Calling.  The docstring therefore **must**
contain a clear description of every argument under an «Args» section as well
as a «Returns» section.  Failing to do so raises a
``DocstringParsingException`` (exactly what happened in the traceback we just
saw).
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool  # type: ignore

# ---------------------------------------------------------------------------
# ❶  Underlying business-logic helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    aggregate_quarterly_to_annual,
    apply_elimination_adjustment,
    compute_raw_percentage,
    get_annual_net_revenue,
    get_elimination_adjustment,
    get_exchange_rate,
    get_quarterly_net_revenues,
    list_regions,
)

# ---------------------------------------------------------------------------
# ❷  Public, schema-compliant tool wrappers
# ---------------------------------------------------------------------------


@_make_tool
def get_annual_net_revenue_tool(region_name: str, fiscal_year: int) -> int:  # noqa: D401
    """Return the *net revenues* for a geographic region and year.

    Args:
        region_name: Case-insensitive region label such as "North America" or
            "Total Net Revenues".
        fiscal_year: Four-digit fiscal year (e.g., **2011**).
    Returns:
        Net revenues expressed in **thousands of USD**.  If the record does not
        exist the function returns ``0``.
    """

    return get_annual_net_revenue(region_name, fiscal_year)


@_make_tool
def compute_raw_percentage_tool(
    part_value: int,
    whole_value: int,
    decimals: int = 2,
) -> float:  # noqa: D401
    """Compute (``part_value / whole_value``) × 100 and round.

    Args:
        part_value: The numerator of the fraction – usually a region’s revenue
            figure.
        whole_value: The denominator – typically the company’s total revenue.
        decimals: Number of decimal places to retain in the result
            (default **2**).
    Returns:
        The naïve percentage value rounded to *decimals* places.
    """

    return compute_raw_percentage(part_value, whole_value, decimals)


@_make_tool
def get_elimination_adjustment_tool(fiscal_year: int) -> float:  # noqa: D401
    """Retrieve the management elimination adjustment for a given year.

    Args:
        fiscal_year: Four-digit fiscal year (e.g., **2011**).
    Returns:
        Percentage-point elimination adjustment applied by management when
        presenting geographic revenue shares.  If no adjustment exists the
        function returns ``0.0``.
    """

    return get_elimination_adjustment(fiscal_year)


@_make_tool
def apply_elimination_adjustment_tool(
    raw_pct: float,
    elimination_pct: float,
    decimals: int = 1,
) -> float:  # noqa: D401
    """Apply an elimination adjustment and round the outcome.

    Args:
        raw_pct: The naïve percentage previously calculated.
        elimination_pct: Percentage-point reduction to subtract.
        decimals: Desired number of decimal places in the final figure
            (default **1**).
    Returns:
        The *adjusted* percentage, rounded to *decimals* decimal places.
    """

    return apply_elimination_adjustment(raw_pct, elimination_pct, decimals)


# -------------------------- supplementary / decoy ---------------------------


@_make_tool
def list_regions_tool(category: Optional[str] = None) -> List[str]:  # noqa: D401
    """List region names stored in the database.

    Args:
        category: Optional filter on the ``regions.category`` column (e.g.,
            "geography").  If *None* no filtering is applied.
    Returns:
        A list of region names satisfying the optional filter.
    """

    return list_regions(category)


@_make_tool
def get_quarterly_net_revenues_tool(region_name: str, fiscal_year: int) -> List[int]:  # noqa: D401
    """Return the four quarterly revenue figures for a region and year.

    Args:
        region_name: Geographic region label (case-insensitive).
        fiscal_year: Four-digit fiscal year.
    Returns:
        A list containing *four* integers (in thousands of USD) ordered Q1 → Q4.
    """

    return get_quarterly_net_revenues(region_name, fiscal_year)


@_make_tool
def aggregate_quarterly_to_annual_tool(quarterly_values: List[int]) -> int:  # noqa: D401
    """Aggregate four quarterly numbers into an annual figure.

    Args:
        quarterly_values: Sequence of four quarterly revenue values (thousands
            USD).
    Returns:
        Sum of the supplied quarterly values.
    """

    return aggregate_quarterly_to_annual(quarterly_values)


@_make_tool
def get_exchange_rate_tool(currency: str, year: int) -> float:  # noqa: D401
    """Return the average FX rate for a currency and year (decoy tool).

    Args:
        currency: ISO currency code, e.g., "EUR" or "JPY".
        year: Four-digit calendar year.
    Returns:
        Average exchange rate versus USD.  Returns ``0.0`` if the pair is not
        present in the database.
    """

    return get_exchange_rate(currency, year)

# ---------------------------------------------------------------------------
# ❸  Public list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    get_annual_net_revenue_tool,
    compute_raw_percentage_tool,
    get_elimination_adjustment_tool,
    apply_elimination_adjustment_tool,
    list_regions_tool,
    get_quarterly_net_revenues_tool,
    aggregate_quarterly_to_annual_tool,
    get_exchange_rate_tool,
]
