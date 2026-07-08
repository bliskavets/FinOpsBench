from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the *domain* helper functions found in ``tools_augmented.py`` as
smolagents-compatible "tools" so they can be called by an LLM via the
ToolCallingAgent used in *agent_runner.py*.

Each wrapper simply re-exports the underlying business-logic function but adds
an informative docstring that follows the Google style expected by
*smolagents*.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_reporting_period_end_dates,
    list_home_equity_product_codes,
    get_home_equity_notional,
    list_consumer_mortgage_segments,
    get_consumer_mortgage_notional,
    list_auto_brands,
    get_auto_loan_notional,
)

###############################################################################
# Core tools needed to solve the task
###############################################################################


@_make_tool
def list_reporting_period_end_dates_tool() -> List[str]:  # noqa: D401
    """Return all reporting period-end dates for which balance data exist.

    Returns:
        List[str]: ISO-8601 dates such as ``"2015-12-31"`` ordered
        chronologically.
    """

    return list_reporting_period_end_dates()


@_make_tool
def list_home_equity_product_codes_tool() -> List[str]:
    """Return product codes that constitute Citi's home-equity portfolio.

    Typical values include ``"FIXED"`` and ``"HELOC"``.

    Returns:
        List[str]: List of product codes present in the database.
    """

    return list_home_equity_product_codes()


@_make_tool
def get_home_equity_notional_tool(period_end: str, product_code: str) -> float:  # noqa: E501
    """Return the outstanding *home-equity* balance for *product_code* at *period_end*.

    Args:
        period_end (str): Reporting period-end date in ISO-8601 format
            (e.g. ``"2015-12-31"``).
        product_code (str): Home-equity product code, e.g. ``"HELOC"`` or
            ``"FIXED"``.

    Returns:
        float: Notional amount in **billions of USD**.
    """

    return get_home_equity_notional(period_end, product_code)

###############################################################################
# Supplementary / distraction tools – not required for the optimal chain
###############################################################################


@_make_tool
def list_consumer_mortgage_segments_tool() -> List[str]:
    """List consumer-mortgage credit segments stored in the database.

    Purely provided as a distractor.

    Returns:
        List[str]: Segment names such as ``"Prime"`` or ``"Sub-Prime"``.
    """

    return list_consumer_mortgage_segments()


@_make_tool
def get_consumer_mortgage_notional_tool(period_end: str, segment: str) -> float:
    """Return consumer-mortgage notional for *segment* at *period_end*.

    Args:
        period_end (str): Reporting period-end date (ISO-8601).
        segment (str): Consumer-mortgage segment name.

    Returns:
        float: Notional amount in billions of USD.
    """

    return get_consumer_mortgage_notional(period_end, segment)


@_make_tool
def list_auto_brands_tool() -> List[str]:
    """Return car brands represented in the auto-loan portfolio (distractor).

    Returns:
        List[str]: Brand names, e.g. ``"BrandA"``.
    """

    return list_auto_brands()


@_make_tool
def get_auto_loan_notional_tool(period_end: str, brand: str) -> float:
    """Return auto-loan notional for *brand* at *period_end*.

    Args:
        period_end (str): Reporting period-end date (ISO-8601).
        brand (str): Car brand.

    Returns:
        float: Notional amount in billions of USD.
    """

    return get_auto_loan_notional(period_end, brand)

###############################################################################
# Aggregate the wrappers into the list expected by agent_runner.py
###############################################################################

TOOLS = [
    list_reporting_period_end_dates_tool,
    list_home_equity_product_codes_tool,
    get_home_equity_notional_tool,
    # Distractors -----------------------------------------------------------
    list_consumer_mortgage_segments_tool,
    get_consumer_mortgage_notional_tool,
    list_auto_brands_tool,
    get_auto_loan_notional_tool,
]
