from __future__ import annotations

"""tool_proxy.py – exposes every helper contained in *tools_augmented.py* as
*smolagents*-compatible tools so that `agent_runner.py` can import and use
them.

The public contract required by `agent_runner.py` is the module-level variable
``TOOLS`` – a list of *callable* objects that have already been decorated with
`@smolagents.tools.tool` (aliased here as ``_make_tool``).  Each wrapper
contains a **Google-style** docstring with explicit *Args* / *Returns* sections
so that *smolagents* can auto-generate a JSON schema for tool invocation.
"""
from typing import Any, Dict, List, Optional, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from the synthetic-environment toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_company_names,
    get_company_id,
    list_acquisitions_for_target,
    list_financial_metrics,
    get_metric_value,
    list_available_years,
    get_yearly_balance_sheet,
    compute_debt_to_assets_ratio,
)

################################################################################
# Wrapper layer – one thin @tool-decorated function per underlying helper
################################################################################


@_make_tool
def list_company_names_tool() -> List[str]:
    """Return the names of **all** companies present in the synthetic DB.

    Returns:
        List[str]: Alphabetically sorted list containing every company name
            stored in the database.
    """

    return list_company_names()


@_make_tool
def get_company_id_tool(company_name: str) -> Optional[int]:
    """Translate a company name into its internal numeric identifier.

    Args:
        company_name (str): Human-readable company name (case-insensitive).

    Returns:
        Optional[int]: The numeric *company_id* if the company exists;
            ``None`` otherwise.
    """

    return get_company_id(company_name)


@_make_tool
def list_acquisitions_for_target_tool(target_name: str) -> List[Dict[str, Any]]:
    """Return acquisition events where *target_name* was the **target** company.

    Args:
        target_name (str): Name of the target company (case-insensitive).

    Returns:
        List[Dict[str, Any]]: Each dict contains keys
        ``id, acquirer_company, target_company, announcement_date, close_date,
        consideration, headline_price_mil``.
    """

    return list_acquisitions_for_target(target_name)


@_make_tool
def list_financial_metrics_tool(acquisition_id: int) -> List[str]:
    """List all metric names recorded for a particular acquisition.

    Args:
        acquisition_id (int): Internal numeric identifier of the acquisition.

    Returns:
        List[str]: Metric names such as ``["total_assets_acquired", ...]``.
    """

    return list_financial_metrics(acquisition_id)


@_make_tool
def get_metric_value_tool(acquisition_id: int, metric_name: str) -> Optional[float]:
    """Fetch a specific metric’s numeric value for an acquisition.

    Args:
        acquisition_id (int): Internal identifier of the acquisition.
        metric_name (str): Name of the metric to retrieve (case-insensitive).

    Returns:
        Optional[float]: Metric value expressed in millions, or ``None`` if the
            metric is absent.
    """

    return get_metric_value(acquisition_id, metric_name)


# ---------------------------------------------------------------------------
# Supplementary / distraction helpers – not required for the optimal solution
# ---------------------------------------------------------------------------


@_make_tool
def list_available_years_tool(company_name: str) -> List[int]:
    """Return fiscal years for which balance-sheet data exist.

    Args:
        company_name (str): Company name to query.

    Returns:
        List[int]: Sorted list of fiscal-year integers available for the given
            company.
    """

    return list_available_years(company_name)


@_make_tool
def get_yearly_balance_sheet_tool(company_name: str, fiscal_year: int) -> Optional[Tuple[float, float]]:
    """Return a company’s year-end balance sheet (noise helper).

    Args:
        company_name (str): Name of the company.
        fiscal_year (int): Fiscal year of interest.

    Returns:
        Optional[Tuple[float, float]]: Tuple ``(total_assets_mil, total_liabilities_mil)``
            if data are available; otherwise ``None``.
    """

    return get_yearly_balance_sheet(company_name, fiscal_year)


@_make_tool
def compute_debt_to_assets_ratio_tool(acquisition_id: int) -> Optional[float]:
    """Convenience helper returning liabilities-to-assets ratio for an acquisition.

    Args:
        acquisition_id (int): Internal identifier of the acquisition.

    Returns:
        Optional[float]: Ratio rounded to three decimals, or ``None`` if the
            required metrics are missing.
    """

    return compute_debt_to_assets_ratio(acquisition_id)


###############################################################################
# Public export – the exact list imported by *agent_runner.py*
###############################################################################

TOOLS = [
    list_company_names_tool,
    get_company_id_tool,
    list_acquisitions_for_target_tool,
    list_financial_metrics_tool,
    get_metric_value_tool,
    # supplementary tools
    list_available_years_tool,
    get_yearly_balance_sheet_tool,
    compute_debt_to_assets_ratio_tool,
]
