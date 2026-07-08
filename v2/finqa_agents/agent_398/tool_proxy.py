from __future__ import annotations

"""Tool wrappers that expose helpers from `tools_augmented.py` to the
*smolagents* framework.

The evaluation harness (`agent_runner.py`) simply imports the list `TOOLS`
from this module, therefore we decorate each helper with
`@smolagents.tools.tool` and register it in that list.
"""

from typing import Optional, Dict

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_company_id_by_legal_name,
    get_metric_id,
    get_financial_amount_thousand,
    convert_thousand_to_million,
    calculate_growth_rate,
    list_available_metrics,
    get_quarterly_stub_value,
)

###############################################################################
# 1️⃣  Tool wrappers
###############################################################################


@_make_tool
def get_company_id_by_legal_name_tool(legal_name: str) -> Optional[int]:
    """Return the database ``company_id`` for an exact legal company name.

    Args:
        legal_name: Exact legal company name (e.g., ``"Entergy New Orleans, Inc."``).

    Returns:
        Surrogate ``company_id`` if the company exists, otherwise ``None``.
    """

    return get_company_id_by_legal_name(legal_name)


@_make_tool
def get_metric_id_tool(metric_name: str) -> Optional[int]:
    """Return the primary-key ``metric_id`` for a given financial metric name.

    Args:
        metric_name: Human-readable metric name (e.g., ``"net revenue"``).

    Returns:
        The associated ``metric_id`` or ``None`` when the metric is absent.
    """

    return get_metric_id(metric_name)


@_make_tool
def get_financial_amount_thousand_tool(
    company_id: int,
    year: int,
    metric_id: int,
) -> Optional[float]:
    """Fetch a financial amount stored in *thousands* of USD.

    Args:
        company_id: Identifier returned from ``get_company_id_by_legal_name_tool``.
        year: Calendar year of interest (e.g., ``2016``).
        metric_id: Identifier returned from ``get_metric_id_tool``.

    Returns:
        Monetary amount in *thousands* of USD, or ``None`` when the fact is missing.
    """

    return get_financial_amount_thousand(company_id, year, metric_id)


@_make_tool
def convert_thousand_to_million_tool(amount_thousand: float) -> float:
    """Convert an amount expressed in *thousands* of USD to *millions* of USD.

    Args:
        amount_thousand: Monetary figure in thousands of dollars.

    Returns:
        The same value expressed in millions of dollars.
    """

    return convert_thousand_to_million(amount_thousand)


@_make_tool
def calculate_growth_rate_tool(
    previous_value: float,
    current_value: float,
    precision: int = 1,
) -> str:
    """Compute the percentage growth rate between two values.

    Args:
        previous_value: The earlier period’s value.
        current_value: The later period’s value.
        precision: Number of decimal places in the formatted result (default ``1``).

    Returns:
        Growth rate formatted like ``"7.9%"``.
    """

    return calculate_growth_rate(previous_value, current_value, precision)


# ---------------------------------------------------------------------------
# Supplementary / red-herring helpers (included for completeness)
# ---------------------------------------------------------------------------


@_make_tool
def list_available_metrics_tool() -> Dict[int, str]:
    """Return a mapping ``metric_id → metric_name`` for all metrics in the DB.

    Returns:
        Dictionary mapping every metric’s id to its human-readable name.
    """

    return list_available_metrics()


@_make_tool
def get_quarterly_stub_value_tool(company_id: int, fiscal_quarter: str) -> Optional[float]:
    """Return a miscellaneous quarterly value from the *quarterly_stub* table.

    Args:
        company_id: Internal identifier of the company whose stub value is requested.
        fiscal_quarter: Quarter label in the form ``"YYYY-Qn"`` (e.g., ``"2020-Q3"``).

    Returns:
        Random noise value (float) or ``None`` if the requested row is absent.
    """

    return get_quarterly_stub_value(company_id, fiscal_quarter)

###############################################################################
# 2️⃣  Registry consumed by `agent_runner.py`
###############################################################################

TOOLS = [
    get_company_id_by_legal_name_tool,
    get_metric_id_tool,
    get_financial_amount_thousand_tool,
    convert_thousand_to_million_tool,
    calculate_growth_rate_tool,
    list_available_metrics_tool,
    get_quarterly_stub_value_tool,
]
