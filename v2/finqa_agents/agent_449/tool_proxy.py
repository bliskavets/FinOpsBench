from __future__ import annotations

"""tool_proxy.py – glue layer that exposes the helper functions living in
``tools_augmented.py`` as *smolagents*-compatible tools.

The evaluation runner (``agent_runner.py``) expects this module to expose a
list variable called ``TOOLS`` that contains *already decorated* tool
functions.  Each wrapper therefore:

1. Calls ``@smolagents.tools.tool`` so that the library can turn the Python
   function into a JSON-schema aware tool object.
2. Provides a complete, parseable docstring *including* a description for every
   argument and the return value – a requirement enforced by *smolagents*’
   docstring parser.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    find_company_id,
    list_companies,
    get_metric_id,
    list_metrics,
    get_metric_value,
    get_income_change_direction,
    signed_net_income_change,
)

###############################################################################
#                                Tool wrappers                               #
###############################################################################


@_make_tool
def find_company_id_tool(company_name: str) -> int:
    """Return the *internal* numeric identifier for a company.

    Args:
        company_name: Exact company name as stored in the database
            (case-sensitive match).

    Returns:
        The integer ``company_id`` that uniquely identifies the company
        inside the SQLite database.
    """
    return find_company_id(company_name)


@_make_tool
def list_companies_tool() -> List[str]:
    """List all company names registered in the database.

    Args:
        None

    Returns:
        A list of company names sorted alphabetically.
    """
    return list_companies()


@_make_tool
def get_metric_id_tool(metric_label: str) -> int:
    """Resolve a human-readable metric label to its internal identifier.

    Args:
        metric_label: Metric label such as ``"net_revenue"`` or
            ``"net_income_change_abs"``.

    Returns:
        The integer ``metric_id`` used as a foreign key within the database.
    """
    return get_metric_id(metric_label)


@_make_tool
def list_metrics_tool() -> List[str]:
    """Return all metric labels known to the database.

    Args:
        None

    Returns:
        A list of metric labels sorted alphabetically.
    """
    return list_metrics()


@_make_tool
def get_metric_value_tool(company_id: int, metric_id: int, year: int) -> float:
    """Fetch the numeric value (in millions of USD) for a given fact.

    Args:
        company_id: Internal identifier of the company.
        metric_id:  Internal identifier of the financial metric.
        year:       Fiscal year of interest, e.g. ``2011``.

    Returns:
        The metric value expressed in *millions* of USD.
    """
    return get_metric_value(company_id, metric_id, year)


@_make_tool
def get_income_change_direction_tool(company_id: int, year: int) -> str:
    """Return whether net income *increased* or *decreased* in the given year.

    Args:
        company_id: Internal identifier of the company.
        year:       Fiscal year of interest.

    Returns:
        The string ``"increase"`` or ``"decrease"``.
    """
    return get_income_change_direction(company_id, year)


@_make_tool
def signed_net_income_change_tool(company_id: int, year: int) -> float:
    """Return the signed change in net income for ``company_id`` in ``year``.

    The helper under the hood combines the absolute change stored in the DB
    with its direction so that callers obtain a positive number for an
    increase and a negative number for a decrease.

    Args:
        company_id: Internal identifier of the company.
        year:       Fiscal year of interest.

    Returns:
        Signed ΔNet-Income (in millions USD).
    """
    return signed_net_income_change(company_id, year)

###############################################################################
#                         List required by the runner                         #
###############################################################################

TOOLS = [
    find_company_id_tool,
    list_companies_tool,
    get_metric_id_tool,
    list_metrics_tool,
    get_metric_value_tool,
    get_income_change_direction_tool,
    signed_net_income_change_tool,
]
