from __future__ import annotations
"""tool_proxy.py
~~~~~~~~~~~~~~~~~
An adapter layer that exposes the helper functions from *tools_augmented.py*
so that they can be consumed by a HuggingFace *smolagents* agent.

Every helper is wrapped with the ``@tool`` decorator from *smolagents* so that
JSON-schemas describing the function signatures are auto-generated.  The list
of wrapped callables is exported as ``TOOLS`` – exactly what *agent_runner.py*
expects to import.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers (imported from the synthetic environment)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_segments,
    get_segments_by_region,
    get_net_sales_local,
    fx_rate_to_usd,
    convert_to_usd,
    compute_sales_change_usd,
    absolute_value,
    subtract_numbers,
    round_to_one_decimal,
    # Distractor helpers – optional but harmless to expose
    get_currency_of_segment,
    average_sales_usd,
)

###############################################################################
# Core tools explicitly referenced in the system prompt
###############################################################################


@_make_tool
def list_all_segments_tool() -> List[str]:
    """Return the names of *every* business segment stored in the database.

    Args:
        None
    Returns:
        A list of full segment names (sorted alphabetically).
    """

    return list_all_segments()


@_make_tool
def get_segments_by_region_tool(region_keyword: str) -> List[str]:
    """Return segment names whose *region* equals *region_keyword*.

    Args:
        region_keyword: A region filter such as ``"Europe"`` or ``"Americas"``
            (case-insensitive equality).
    Returns:
        A list of matching segment names (sorted alphabetically).
    """

    return get_segments_by_region(region_keyword)


@_make_tool
def get_net_sales_local_tool(segment_name: str, year: int) -> Tuple[float, str]:
    """Fetch a segment's *net-sales* figure and currency for a given year.

    Args:
        segment_name: Exact business-segment name (e.g.,
            ``"Metal Beverage Packaging, Europe"``).
        year: Fiscal year (e.g., ``2010``).
    Returns:
        A tuple ``(net_sales, currency)`` where:
            • *net_sales* – numeric value expressed in the segment's local
              currency.
            • *currency*  – ISO currency code such as ``"USD"`` or ``"EUR"``.
    """

    return get_net_sales_local(segment_name, year)


@_make_tool
def fx_rate_to_usd_tool(currency: str, year: int) -> float:
    """Return the historical FX rate (*local-units per 1 USD*).

    Args:
        currency: ISO currency code, e.g. ``"EUR"``.
        year: Fiscal year whose FX rate should be retrieved.
    Returns:
        Number of *currency* units equivalent to one US dollar in *year*.
    """

    return fx_rate_to_usd(currency, year)


@_make_tool
def convert_to_usd_tool(amount: float, currency: str, year: int) -> float:
    """Convert *amount* from *currency* into US dollars.

    Args:
        amount: Monetary amount expressed in *currency* units.
        currency: ISO currency code corresponding to *amount*.
        year: Fiscal year whose FX rate should be applied.
    Returns:
        The USD-equivalent amount.
    """

    return convert_to_usd(amount, currency, year)


@_make_tool
def compute_sales_change_usd_tool(segment_name: str, start_year: int, end_year: int) -> float:
    """Compute the change in a segment's net sales (USD) between two years.

    Args:
        segment_name: Full business-segment name.
        start_year: Earlier fiscal year (baseline).
        end_year: Later fiscal year for comparison.
    Returns:
        Positive value if sales increased, negative if they decreased.
    """

    return compute_sales_change_usd(segment_name, start_year, end_year)


@_make_tool
def absolute_value_tool(number: float) -> float:
    """Return the absolute (non-negative) value of *number*.

    Args:
        number: Any real number.
    Returns:
        ``|number|`` – its absolute magnitude.
    """

    return absolute_value(number)


@_make_tool
def subtract_numbers_tool(minuend: float, subtrahend: float) -> float:
    """Return *minuend − subtrahend*.

    Args:
        minuend: The quantity from which *subtrahend* will be deducted.
        subtrahend: The quantity to subtract.
    Returns:
        The arithmetic difference.  The result may be negative.
    """

    return subtract_numbers(minuend, subtrahend)


@_make_tool
def round_to_one_decimal_tool(number: float) -> float:
    """Round *number* to one decimal place.

    Args:
        number: Numeric value to be rounded.
    Returns:
        The rounded value with exactly one digit after the decimal point.
    """

    return round_to_one_decimal(number)

###############################################################################
# Supplementary / "distractor" tools – not needed for the optimal solution
###############################################################################


@_make_tool
def get_currency_of_segment_tool(segment_name: str) -> str:
    """Return the primary reporting currency for *segment_name*.

    Args:
        segment_name: Exact business-segment name.
    Returns:
        ISO currency code (e.g., ``"USD"``).
    """

    return get_currency_of_segment(segment_name)


@_make_tool
def average_sales_usd_tool(segment_name: str, start_year: int, end_year: int) -> float:
    """Return the *average* net-sales figure (USD) over a multi-year period.

    Args:
        segment_name: Full business-segment name.
        start_year: First fiscal year in the period (inclusive).
        end_year: Last fiscal year in the period (inclusive).
    Returns:
        Average net sales expressed in US dollars.
    """

    return average_sales_usd(segment_name, start_year, end_year)

# ---------------------------------------------------------------------------
# Public export expected by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    # Core tools referenced in the system prompt
    list_all_segments_tool,
    get_segments_by_region_tool,
    get_net_sales_local_tool,
    fx_rate_to_usd_tool,
    convert_to_usd_tool,
    compute_sales_change_usd_tool,
    absolute_value_tool,
    subtract_numbers_tool,
    round_to_one_decimal_tool,
    # Extras / distractors
    get_currency_of_segment_tool,
    average_sales_usd_tool,
]