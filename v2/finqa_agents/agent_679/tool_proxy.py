from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin adapter that exposes the domain-specific helper functions defined in
`tools_augmented.py` to *smolagents* by decorating each helper with
`@_make_tool` (from `smolagents.tools`).

The resulting callables are collected into the `TOOLS` list which is imported
by `agent_runner.py` when constructing the `ToolCallingAgent`.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_available_years,
    list_capex_category_codes,
    get_category_description,
    filter_codes_by_keyword,
    get_capex_value,
    calculate_percentage,
    get_year_id,
    list_kpi_metrics,
    get_kpi_value,
    add,
    subtract,
)

# ---------------------------------------------------------------------------
# Primary tools (needed to solve the task)
# ---------------------------------------------------------------------------


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return all fiscal years present in the finance database.

    Returns:
        List[int]: e.g. ``[2013, 2014, 2015, 2016, 2017]``.
    """

    return list_available_years()


@_make_tool
def list_capex_category_codes_tool(year: int) -> List[str]:
    """Return every CAPEX category *code* that has a numeric value for *year*.

    Args:
        year (int): Fiscal year (e.g. ``2015``).

    Returns:
        List[str]: List of category codes.
    """

    return list_capex_category_codes(year)


@_make_tool
def get_category_description_tool(code: str) -> Optional[str]:
    """Translate a category *code* into its human-readable description.

    Args:
        code (str): Machine-readable code (e.g. ``"CAPEX_GAAP"``).

    Returns:
        Optional[str]: Description, or ``None`` if the code is unknown.
    """

    return get_category_description(code)


@_make_tool
def filter_codes_by_keyword_tool(codes: List[str], keyword: str) -> List[str]:
    """Filter *codes* whose description contains *keyword* (case-insensitive).

    Args:
        codes (List[str]): Candidate category codes.
        keyword (str): Keyword to search for.

    Returns:
        List[str]: Subset of *codes* matching the criterion.
    """

    return filter_codes_by_keyword(codes, keyword)


@_make_tool
def get_capex_value_tool(year: int, category_code: str) -> Optional[float]:
    """Fetch the numeric CAPEX value for *(year, category_code)*.

    Args:
        year (int): Fiscal year.
        category_code (str): CAPEX category code.

    Returns:
        Optional[float]: Value in USD millions, or ``None`` if absent.
    """

    return get_capex_value(year, category_code)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 2) -> float:
    """Calculate ``(part / whole) × 100`` rounded to *decimals* places.

    Args:
        part (float): Numerator.
        whole (float): Denominator (must not be zero).
        decimals (int, optional): Decimal places. Defaults to ``2``.

    Returns:
        float: Percentage value.
    """

    return calculate_percentage(part, whole, decimals)

# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not required for the optimal solution
# ---------------------------------------------------------------------------


@_make_tool
def get_year_id_tool(fiscal_year: int) -> Optional[int]:
    """Return the internal ``year_id`` for *fiscal_year*.

    Args:
        fiscal_year (int): Fiscal year, e.g. ``2015``.

    Returns:
        Optional[int]: Internal identifier or ``None``.
    """

    return get_year_id(fiscal_year)


@_make_tool
def list_kpi_metrics_tool(year: int) -> List[str]:
    """List KPI metric names available for *year* (noise helper).

    Args:
        year (int): Fiscal year.

    Returns:
        List[str]: KPI metric names.
    """

    return list_kpi_metrics(year)


@_make_tool
def get_kpi_value_tool(year: int, metric_name: str) -> Optional[float]:
    """Retrieve the KPI value for ``(year, metric_name)``.

    Args:
        year (int): Fiscal year.
        metric_name (str): Metric name.

    Returns:
        Optional[float]: Metric value or ``None``.
    """

    return get_kpi_value(year, metric_name)


@_make_tool
def add_tool(a: float, b: float) -> float:
    """Return ``a + b``.

    Args:
        a (float): First operand.
        b (float): Second operand.

    Returns:
        float: Sum.
    """

    return add(a, b)


@_make_tool
def subtract_tool(a: float, b: float) -> float:
    """Return ``a - b``.

    Args:
        a (float): Minuend.
        b (float): Subtrahend.

    Returns:
        float: Difference.
    """

    return subtract(a, b)

# ---------------------------------------------------------------------------
# Toolbox registry expected by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_years_tool,
    list_capex_category_codes_tool,
    get_category_description_tool,
    filter_codes_by_keyword_tool,
    get_capex_value_tool,
    calculate_percentage_tool,
    # supplementary
    get_year_id_tool,
    list_kpi_metrics_tool,
    get_kpi_value_tool,
    add_tool,
    subtract_tool,
]
