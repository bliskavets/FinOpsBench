from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose **smolagents** tool wrappers around the helper functions contained in
`tools_augmented.py`.  The list named `TOOLS` is imported by *agent_runner.py*
and therefore has to contain **callable objects already decorated** with
`smolagents.tools.tool` so that the framework can issue them as tool calls.
"""

from typing import List, Dict, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level helper functions that do the actual work (no LLM involvement).
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    get_company_id,
    list_metric_codes,
    get_metric_id,
    get_metric_description,
    search_metrics_by_keyword,
    get_metric_value,
    fetch_time_series,
    calculate_difference,
    format_as_signed_one_decimal,
    get_economic_indicator,
)

# ---------------------------------------------------------------------------
# Wrap each helper in a smolagents-compatible tool.
# ---------------------------------------------------------------------------

@_make_tool
def list_companies_tool() -> List[str]:
    """Return an alphabetically sorted list of all company names in the DB.

    Returns:
        List[str]: Company names.
    """

    return list_companies()


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Translate *company_name* to its internal numeric identifier.

    Args:
        company_name (str): Full legal name of the company.

    Returns:
        int: Primary-key value from the ``companies`` table.
    """

    return get_company_id(company_name)


@_make_tool
def list_metric_codes_tool() -> List[str]:
    """List every metric code available in the database.

    Returns:
        List[str]: Metric codes such as "DEBT_TO_CAPITAL".
    """

    return list_metric_codes()


@_make_tool
def get_metric_id_tool(metric_code: str) -> int:
    """Return the numeric identifier for *metric_code*.

    Args:
        metric_code (str): Metric code (e.g. "DEBT_TO_CAPITAL").

    Returns:
        int: Primary-key value from the ``metrics`` table.
    """

    return get_metric_id(metric_code)


@_make_tool
def get_metric_description_tool(metric_code: str) -> str:
    """Fetch the human-readable description of *metric_code*.

    Args:
        metric_code (str): Code whose description is requested.

    Returns:
        str: Text from the ``description`` column.
    """

    return get_metric_description(metric_code)


@_make_tool
def search_metrics_by_keyword_tool(keyword: str) -> List[str]:
    """Find metric codes whose description contains *keyword* (case-insensitive).

    Args:
        keyword (str): Search term (e.g. "debt").

    Returns:
        List[str]: Matching metric codes.
    """

    return search_metrics_by_keyword(keyword)


@_make_tool
def get_metric_value_tool(company_name: str, metric_code: str, year: int) -> float:
    """Retrieve the numeric value for a (company, metric, year) triple.

    Args:
        company_name (str): Company name.
        metric_code  (str): Metric code.
        year         (int): Fiscal year.

    Returns:
        float: Ratio expressed in percentage points.
    """

    return get_metric_value(company_name, metric_code, year)


@_make_tool
def fetch_time_series_tool(company_name: str, metric_code: str) -> Dict[int, float]:
    """Return all yearly values for *metric_code* of *company_name*.

    Args:
        company_name (str): Company whose series is requested.
        metric_code  (str): Metric to fetch.

    Returns:
        Dict[int, float]: Mapping year → value.
    """

    return fetch_time_series(company_name, metric_code)


@_make_tool
def calculate_difference_tool(old_value: float, new_value: float) -> float:
    """Compute the change in percentage points (Δ = new − old).

    Args:
        old_value (float): Baseline value.
        new_value (float): Comparison value.

    Returns:
        float: Difference in percentage points.
    """

    return calculate_difference(old_value, new_value)


@_make_tool
def format_as_signed_one_decimal_tool(value: float) -> str:
    """Format *value* with one decimal place, preserving the minus sign.

    Args:
        value (float): Number to format.

    Returns:
        str: Formatted string like "-2.4".
    """

    return format_as_signed_one_decimal(value)


@_make_tool
def get_economic_indicator_tool(country: str, indicator: str, year: int) -> Optional[float]:
    """Return a macro-economic indicator value (mostly a distraction).

    Args:
        country   (str): Country name (e.g. "USA").
        indicator (str): Indicator code (e.g. "GDP_GROWTH").
        year      (int): Calendar year.

    Returns:
        Optional[float]: Indicator value if present; ``None`` otherwise.
    """

    return get_economic_indicator(country, indicator, year)


# ---------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    list_companies_tool,
    get_company_id_tool,
    list_metric_codes_tool,
    get_metric_id_tool,
    get_metric_description_tool,
    search_metrics_by_keyword_tool,
    get_metric_value_tool,
    fetch_time_series_tool,
    calculate_difference_tool,
    format_as_signed_one_decimal_tool,
    get_economic_indicator_tool,
]

__all__ = ["TOOLS"]
