from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the *domain* helpers implemented in ``tools_augmented.py`` as
smolagents-compatible *tools* so that external driver scripts (e.g.
``agent_runner.py``) can build a ``ToolCallingAgent`` without importing
our original ``agent.py`` implementation.

Each function below is a **thin wrapper** around the real helper of the
same name that lives in ``tools_augmented.py``.  The only purpose of the
wrapper is to attach the ``@tool`` decorator expected by the
*smolagents* runtime and to provide a docstring that explicitly documents
all parameters and the return value — a requirement enforced by the
library.
"""

from typing import List

from smolagents.tools import tool as _make_tool  # decorator alias

# ---------------------------------------------------------------------------
# Underlying business-logic helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_companies,
    get_company_id,
    list_metric_codes,
    get_metric_id,
    list_years_with_data,
    get_financial_value,
    compute_absolute_percent_change,
    get_random_financial_quote,
)

################################################################################
#                                TOOL WRAPPERS                                 #
################################################################################


@_make_tool
def list_available_companies_tool() -> List[str]:
    """Return an alphabetically-sorted list of all companies stored in the DB.

    Returns:
        List[str]: Company names sorted A→Z.
    """

    return list_available_companies()


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Return the internal identifier (``company_id``) for *company_name*.

    Args:
        company_name (str): Exact company name as it appears in the database.

    Returns:
        int: The unique numeric identifier of the company.
    """

    return get_company_id(company_name)


@_make_tool
def list_metric_codes_tool() -> List[str]:
    """List the metric *codes* available in the database.

    Returns:
        List[str]: Codes such as ``"net_revenue"`` or ``"operating_income"``.
    """

    return list_metric_codes()


@_make_tool
def get_metric_id_tool(metric_code: str) -> int:
    """Return the internal identifier (``metric_id``) for *metric_code*.

    Args:
        metric_code (str): Metric code, e.g., ``"net_revenue"``.

    Returns:
        int: Numeric identifier of the metric.
    """

    return get_metric_id(metric_code)


@_make_tool
def list_years_with_data_tool(company_id: int, metric_id: int) -> List[int]:
    """List the fiscal years that contain data for (company, metric).

    Args:
        company_id (int): Identifier of the company.
        metric_id  (int): Identifier of the metric.

    Returns:
        List[int]: Sorted list of fiscal years, e.g., ``[2006, 2007, 2008]``.
    """

    return list_years_with_data(company_id, metric_id)


@_make_tool
def get_financial_value_tool(company_id: int, metric_id: int, year: int) -> float:
    """Return the numeric value for a (company, metric, fiscal year) tuple.

    Args:
        company_id (int): Identifier of the company.
        metric_id  (int): Identifier of the metric.
        year       (int): Fiscal year of interest.

    Returns:
        float: Value expressed in *millions* of USD.
    """

    return get_financial_value(company_id, metric_id, year)


@_make_tool
def compute_absolute_percent_change_tool(old_value: float, new_value: float) -> float:
    """Compute ``|new − old| / old × 100`` rounded to one decimal place.

    Args:
        old_value (float): Baseline value (denominator).
        new_value (float): Comparison value (numerator).

    Returns:
        float: Absolute percent change rounded to 1 decimal place.
    """

    return compute_absolute_percent_change(old_value, new_value)


@_make_tool
def get_random_financial_quote_tool(company_name: str) -> str:
    """Return a random (tongue-in-cheek) analyst quote about *company_name*.

    This function is a **distractor** — it is *not* required to answer the
    core question but is exposed to mimic a realistic, noisy toolset.

    Args:
        company_name (str): Name of the company.

    Returns:
        str: A random quote.
    """

    return get_random_financial_quote(company_name)


# ---------------------------------------------------------------------------
# Public export that ``agent_runner.py`` expects
# ---------------------------------------------------------------------------
TOOLS = [
    list_available_companies_tool,
    get_company_id_tool,
    list_metric_codes_tool,
    get_metric_id_tool,
    list_years_with_data_tool,
    get_financial_value_tool,
    compute_absolute_percent_change_tool,
    get_random_financial_quote_tool,
]