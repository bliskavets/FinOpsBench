from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
This file exposes the *exact same* public helpers defined in ``tools_augmented.py``
as smolagents-compatible tools so that **agent_runner.py** can import and use
them.  Each wrapper is decorated with ``@_make_tool`` which converts a normal
Python function into a ``Tool`` instance understood by *smolagents*.

The list called ``TOOLS`` is what ``agent_runner.py`` expects to find.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Public helpers coming from the augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_companies,
    list_available_metrics,
    get_company_first_year,
    get_company_metric_years,
    get_company_metric_value,
    calculate_percentage_return,
    get_dividend_yield,
    get_holiday_name,
)

# ---------------------------------------------------------------------------
# ✅  Primary tools – required for the shareholder-return calculation
# ---------------------------------------------------------------------------


@_make_tool
def list_available_companies_tool() -> List[str]:
    """Return every company / index name present in the synthetic database."""

    return list_available_companies()


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return every financial metric that can be queried via the tools layer."""

    return list_available_metrics()


@_make_tool
def get_company_first_year_tool(
    company: str,
    metric: str | None = "CUMULATIVE_VALUE",
) -> Optional[int]:
    """Return the earliest fiscal year for which *metric* is recorded.

    Args:
        company: Exact company / index name as stored in the DB.
        metric:  Financial metric to inspect (defaults to ``"CUMULATIVE_VALUE"``).

    Returns:
        The first fiscal year (e.g. ``2010``) or ``None`` if no data exists.
    """

    return get_company_first_year(company, metric or "CUMULATIVE_VALUE")


@_make_tool
def get_company_metric_years_tool(
    company: str,
    metric: str | None = "CUMULATIVE_VALUE",
) -> List[int]:
    """List all fiscal years that have a recorded *metric* value for *company*.

    Args:
        company: Company / index whose data we want to inspect.
        metric:  Financial metric name (defaults to ``"CUMULATIVE_VALUE"``).

    Returns:
        A sorted list of fiscal-year integers (e.g. ``[2010, 2011, 2012]``).
    """

    return get_company_metric_years(company, metric or "CUMULATIVE_VALUE")


@_make_tool
def get_company_metric_value_tool(
    company: str,
    year: int,
    metric: str | None = "CUMULATIVE_VALUE",
) -> Optional[float]:
    """Retrieve the numeric *metric* value for *company* in *year*.

    Args:
        company: Company / index name.
        year:    Fiscal year of interest (e.g. ``2014``).
        metric:  Metric name (defaults to ``"CUMULATIVE_VALUE"``).

    Returns:
        The metric value as ``float`` or ``None`` if missing.
    """

    return get_company_metric_value(company, year, metric or "CUMULATIVE_VALUE")


@_make_tool
def calculate_percentage_return_tool(start_value: float, end_value: float) -> str:
    """Convert two monetary amounts into a rounded percentage-return string.

    Args:
        start_value: Beginning value of the investment (e.g. ``100.0``).
        end_value:   Ending value of the investment   (e.g. ``254.0``).

    Returns:
        A human-readable percentage string such as ``"154%"``.
    """

    return calculate_percentage_return(start_value, end_value)


# ---------------------------------------------------------------------------
# 🎲  Distraction / supplementary tools – *not* required for the optimal plan
# ---------------------------------------------------------------------------


@_make_tool
def get_dividend_yield_tool(company: str, year: int) -> Optional[float]:
    """Return the dividend yield for *company* in *year* (decoy helper).

    Args:
        company: Company / index name.
        year:    Fiscal year.

    Returns:
        Dividend yield as a float, or ``None`` if unavailable.
    """

    return get_dividend_yield(company, year)


@_make_tool
def get_holiday_name_tool(date_yyyy_mm_dd: str) -> Optional[str]:
    """Return the U.S. holiday (if any) on the given ISO-formatted date.

    Args:
        date_yyyy_mm_dd: Date string in the form ``YYYY-MM-DD``.

    Returns:
        Holiday name if the date is a holiday, otherwise ``None``.
    """

    return get_holiday_name(date_yyyy_mm_dd)


# ---------------------------------------------------------------------------
# 📜  Aggregate list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_companies_tool,
    list_available_metrics_tool,
    get_company_first_year_tool,
    get_company_metric_years_tool,
    get_company_metric_value_tool,
    calculate_percentage_return_tool,
    get_dividend_yield_tool,
    get_holiday_name_tool,
]
