from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the *domain* helper functions in ``tools_augmented.py`` to the
*smolagents* execution framework.

Each helper is wrapped with the ``@_make_tool`` decorator so that the
agent can invoke it via the function-calling interface offered by the
OpenAI chat models.  A single list – ``TOOLS`` – is exported for easy
consumption by ``agent_runner.py``.
"""

from typing import Any, Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level helper functions (touch the SQLite DB)
# ---------------------------------------------------------------------------
from tools_augmented import (
    fetch_metric_amount,
    get_all_metric_values,
    get_total_vendor_receivables,
    list_available_fiscal_years,
    list_derivative_contracts,
    list_metrics_available_for_year,
    list_vendor_names,
)

###############################################################################
# Public tool wrappers – properly documented for smolagents                  #
###############################################################################


@_make_tool
def list_available_fiscal_years_tool() -> List[str]:
    """Return every fiscal year stored in the synthetic finance database.

    Args:
    Returns:
        List[str]: A list of four-digit fiscal-year strings, sorted
            chronologically (e.g., ``["2003", "2004", "2005", ...]``).
    """

    return list_available_fiscal_years()


@_make_tool
def list_metrics_available_for_year_tool(year: str) -> List[str]:
    """List allowance metrics that are recorded for the supplied fiscal year.

    Args:
        year (str): Four-digit fiscal year (e.g., ``"2006"``).

    Returns:
        List[str]: Metric names that exist for *year* – for example
        ``["beginning_balance", "charged_to_costs", "deductions", "ending_balance"]``.
    """

    return list_metrics_available_for_year(year)


@_make_tool
def fetch_metric_amount_tool(year: str, metric_name: str) -> int:
    """Return the numeric *amount* (in millions) for a metric/year pair.

    Args:
        year (str): Fiscal year (e.g., ``"2004"``).
        metric_name (str): Name of the allowance metric – e.g.,
            ``"beginning_balance"``.

    Returns:
        int: The amount expressed in **millions** of USD.

    Raises:
        ValueError: If *metric_name* is not present for *year*.
    """

    amount = fetch_metric_amount(year, metric_name)
    if amount is None:
        raise ValueError(
            f"Metric '{metric_name}' not found for fiscal year {year}."
        )
    return amount


@_make_tool
def get_all_metric_values_tool(metric_name: str) -> Dict[str, int]:
    """Retrieve the values of *metric_name* across *all* fiscal years.

    Args:
        metric_name (str): One of the allowance metrics (e.g.,
            ``"beginning_balance"``).

    Returns:
        Dict[str, int]: Mapping ``{year: amount}`` where *amount* is in
        millions of USD.
    """

    return get_all_metric_values(metric_name)


# ---------------------------------------------------------------------------
# Distraction / supplementary tools – not necessary for the optimal answer
# ---------------------------------------------------------------------------

@_make_tool
def list_vendor_names_tool(year: str) -> List[str]:
    """Return vendor names that have *non-trade* receivables outstanding.

    Args:
        year (str): Fiscal year for which to list vendor names.

    Returns:
        List[str]: Alphabetically-sorted vendor names.
    """

    return list_vendor_names(year)


@_make_tool
def get_total_vendor_receivables_tool(year: str) -> float:
    """Return the aggregate *vendor* receivables for the given fiscal year.

    Args:
        year (str): Four-digit fiscal year (e.g., ``"2006"``).

    Returns:
        float: Total vendor receivables measured in millions of USD.
    """

    return get_total_vendor_receivables(year)


@_make_tool
def list_derivative_contracts_tool(year: str) -> List[Dict[str, Any]]:
    """List derivative contracts that were outstanding during *year*.

    Args:
        year (str): Fiscal year to query.

    Returns:
        List[Dict[str, Any]]: Each dict contains keys such as
        ``contract_type``, ``notional_millions``, and ``gain_loss_millions``.
    """

    return list_derivative_contracts(year)


# ---------------------------------------------------------------------------
# "Public" list of tools – imported by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_fiscal_years_tool,
    list_metrics_available_for_year_tool,
    fetch_metric_amount_tool,
    get_all_metric_values_tool,
    list_vendor_names_tool,
    get_total_vendor_receivables_tool,
    list_derivative_contracts_tool,
]
