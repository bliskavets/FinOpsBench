from __future__ import annotations

"""tool_proxy.py – registration layer for *smolagents*

This module exposes a thin wrapper around the public helpers defined in
*tools_augmented.py*.  Each wrapper is decorated with
`@smolagents.tools.tool` so that the HuggingFace *smolagents* framework can
inspect the signature, parse the docstring and build an OpenAI-function-call
JSON schema.

Important:  *smolagents* **requires** every parameter mentioned in the type
signature to be described in the docstring.  The previous version of this file
was missing those descriptions which caused a
`DocstringParsingException`.  The docstrings below have therefore been
expanded to include an `Args:` section that documents **all** parameters.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain helpers – the real logic lives in *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_metrics,
    list_fiscal_years_for_metric,
    get_metric_amount,
    get_stock_based_compensation,
    get_income_tax_benefit_on_stock_comp,
    get_marketing_tax_benefit,  # distraction helper
)

# ---------------------------------------------------------------------------
# One wrapper per public helper, each with a fully-specified docstring
# ---------------------------------------------------------------------------


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return every metric name present in the finance database.

    Args:
        (none)

    Returns:
        A list of metric names in alphabetical order.
    """

    return list_available_metrics()


@_make_tool
def list_fiscal_years_for_metric_tool(metric_name: str) -> List[int]:
    """List the fiscal years in which *metric_name* has a recorded amount.

    Args:
        metric_name: The exact metric identifier (e.g. ``"stock_based_compensation"``).

    Returns:
        A list of fiscal years sorted in descending order (e.g. ``[2018, 2017, 2016]``).
    """

    return list_fiscal_years_for_metric(metric_name)


@_make_tool
def get_metric_amount_tool(metric_name: str, fiscal_year: int) -> float:
    """Return the numeric amount stored for *metric_name* in *fiscal_year*.

    Args:
        metric_name: The metric you want to query (see ``list_available_metrics_tool``).
        fiscal_year: The calendar year of interest (e.g. ``2017``).

    Returns:
        The amount recorded in the database (usually in USD millions).
    """

    return get_metric_amount(metric_name, fiscal_year)


@_make_tool
def get_stock_based_compensation_tool(year: int) -> float:
    """Return *pre-tax* stock-based compensation expense for *year*.

    Args:
        year: Fiscal year (e.g. ``2016``).

    Returns:
        Stock-based compensation expense in USD millions.
    """

    return get_stock_based_compensation(year)


@_make_tool
def get_income_tax_benefit_on_stock_comp_tool(year: int) -> float:
    """Return the income-tax benefit tied to stock-based compensation for *year*.

    The value may be negative because it is a *benefit* (i.e. reduces tax
    expense).

    Args:
        year: Fiscal year of interest (e.g. ``2016``).

    Returns:
        The income-tax benefit in USD millions (often a negative number).
    """

    return get_income_tax_benefit_on_stock_comp(year)


@_make_tool
def get_marketing_tax_benefit_tool(year: int) -> float:
    """Return the income-tax benefit related to *marketing* expenses for *year*.

    This tool is intentionally *not* required to answer the target question;
    it exists only to increase the search space.

    Args:
        year: Fiscal year of interest.

    Returns:
        Marketing-related income-tax benefit (USD millions).
    """

    return get_marketing_tax_benefit(year)


# ---------------------------------------------------------------------------
# Public registry expected by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    list_available_metrics_tool,
    list_fiscal_years_for_metric_tool,
    get_metric_amount_tool,
    get_stock_based_compensation_tool,
    get_income_tax_benefit_on_stock_comp_tool,
    get_marketing_tax_benefit_tool,
]
