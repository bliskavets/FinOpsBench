from __future__ import annotations

"""tool_proxy.py
---------------------------------------------------------------------
Expose the helpers contained in ``tools_augmented.py`` as *smolagents*
compatible tools.  Each helper is wrapped with the ``@_make_tool``
decorator and supplied with a doc-string that explicitly documents *all*
parameters – a requirement for *smolagents* to auto-generate the JSON
schema used in OpenAI-tool-calling.
"""

from typing import Any, List, Optional

from tools_augmented import (
    list_business_segments,
    get_segment_revenue,
    compute_total_revenue,
    calculate_percentage_change,
    format_as_percentage,
    get_operating_metric,
    get_fx_rate,
)

# ---------------------------------------------------------------------------
# Import the decorator.  Provide a graceful fallback so the module remains
# importable when *smolagents* is not installed (e.g. during static analysis).
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ModuleNotFoundError:  # pragma: no cover

    def _make_tool(func):  # type: ignore
        """No-op replacement when *smolagents* is absent."""

        return func

# ---------------------------------------------------------------------------
# Core revenue-oriented tools
# ---------------------------------------------------------------------------


@_make_tool
def list_business_segments_tool() -> List[str]:
    """Return an alphabetically sorted list of business segment names.

    Args:
    Returns:
        A list containing every segment name present in the synthetic DB
        – for example ``["Compensation", "Consulting", "Outsourcing", ...]``.
    """

    return list_business_segments()


@_make_tool
def get_segment_revenue_tool(year: int, segment_name: str) -> float:
    """Return the revenue for a **single** business segment in a fiscal year.

    Args:
        year: Fiscal year of interest (e.g. ``2010``).
        segment_name: Name of the business segment (e.g. ``"Outsourcing"``).

    Returns:
        Revenue figure in *millions* of USD for ``segment_name`` during
        ``year``.  If no row exists the function returns ``0.0``.
    """

    return get_segment_revenue(year, segment_name)


@_make_tool
def compute_total_revenue_tool(year: int) -> float:
    """Calculate *consolidated* revenue for a fiscal year.

    Args:
        year: Fiscal year whose total revenue is requested (e.g. ``2009``).

    Returns:
        The sum of revenues across **all** segments for ``year`` expressed in
        millions of USD.
    """

    return compute_total_revenue(year)


@_make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float) -> float:
    """Compute the percentage change between two numeric values.

    Args:
        new_value: The more recent / compared-to value.
        old_value: The baseline value.

    Returns:
        Percentage change calculated as ``(new_value − old_value) / old_value *
        100`` rounded to one decimal place.  A ``ZeroDivisionError`` is raised
        when ``old_value`` is zero.
    """

    return calculate_percentage_change(new_value, old_value)


@_make_tool
def format_as_percentage_tool(value: float) -> str:
    """Format a numeric percentage as a human-readable string.

    Args:
        value: Numeric percentage (e.g. ``66.6``).

    Returns:
        String representation with one decimal place and a trailing percent
        sign, e.g. ``"66.6%"``.
    """

    return format_as_percentage(value)

# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not necessary for the target question
# but exposed for completeness.
# ---------------------------------------------------------------------------


@_make_tool
def get_operating_metric_tool(year: int, metric_name: str) -> Optional[float]:
    """Fetch an operating metric (e.g. ``"operating_margin"``) for a year.

    Args:
        year: Fiscal year (e.g. ``2010``).
        metric_name: Name of the metric to retrieve (e.g. ``"operating_income"``).

    Returns:
        The metric value if present, otherwise ``None``.
    """

    return get_operating_metric(year, metric_name)


@_make_tool
def get_fx_rate_tool(date: str, currency: str) -> Optional[float]:
    """Retrieve an FX rate to USD on a specific date.

    Args:
        date: Calendar date in ISO format ``YYYY-MM-DD``.
        currency: ISO-4217 currency code (e.g. ``"EUR"``).

    Returns:
        The FX rate as a float if available, otherwise ``None``.
    """

    return get_fx_rate(date, currency)

# ---------------------------------------------------------------------------
# Public list of wrapped tool functions – imported by ``agent_runner.py``.
# ---------------------------------------------------------------------------

TOOLS: List[Any] = [
    list_business_segments_tool,
    get_segment_revenue_tool,
    compute_total_revenue_tool,
    calculate_percentage_change_tool,
    format_as_percentage_tool,
    get_operating_metric_tool,
    get_fx_rate_tool,
]
