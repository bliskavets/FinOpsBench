from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helpers from ``tools_augmented.py`` as *smolagents* tools so that
`agent_runner.py` can simply do ``from tool_proxy import TOOLS``.

smolagents inspects the *docstrings* to build OpenAI-functions schemas; **every
parameter for every wrapped function must be documented**.  The previous
version missed the argument documentation for ``get_exposure_tool`` which
caused a ``DocstringParsingException``.  This file fixes that oversight.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_risk_category_id,
    get_fiscal_year_id,
    get_var_value,
    list_risk_categories,
    list_available_metrics,
    get_all_var_metrics_for_category_year,
    get_exposure,
)

###############################################################################
# 🛠️  smolagents-compatible wrappers
###############################################################################


@_make_tool
def get_risk_category_id_tool(category_name: str) -> int:  # noqa: D401
    """Return the internal id for a *risk category* name.

    Args:
        category_name: Human-readable risk-category label such as
            ``"interest rates"`` (case-insensitive).
    Returns:
        Integer primary-key from the ``risk_categories`` table.
    """

    return get_risk_category_id(category_name)


@_make_tool
def get_fiscal_year_id_tool(year: int) -> int:  # noqa: D401
    """Return the internal id for a calendar *year* (e.g., 2016).

    Args:
        year: Four-digit calendar year.
    Returns:
        Integer id from the ``fiscal_years`` table corresponding to *year*.
    """

    return get_fiscal_year_id(year)


@_make_tool
def get_var_value_tool(category_id: int, year_id: int, metric_name: str) -> float:  # noqa: D401,E501
    """Fetch a VaR (or other metric) value expressed in USD *millions*.

    Args:
        category_id: Primary-key id of the risk category.
        year_id: Primary-key id of the fiscal year.
        metric_name: Metric label – for the target task it should be
            ``"avg_daily_var"`` but other (decoy) names also exist.
    Returns:
        Numeric value in millions of US dollars.
    """

    return get_var_value(category_id, year_id, metric_name)


@_make_tool
def list_risk_categories_tool() -> List[str]:  # noqa: D401
    """List every distinct risk-category name present in the database.

    Returns:
        A list of risk-category names (strings).
    """

    return list_risk_categories()


@_make_tool
def list_available_metrics_tool() -> List[str]:  # noqa: D401
    """List every *metric* name stored in the database (includes decoys).

    Returns:
        A list of metric names (strings).
    """

    return list_available_metrics()


@_make_tool
def get_all_var_metrics_for_category_year_tool(category_name: str, year: int) -> Dict[str, float]:  # noqa: D401,E501
    """Return *all* metric values for a given category/year pair.

    Args:
        category_name: Risk-category label (case-insensitive).
        year: Calendar year.
    Returns:
        Dictionary mapping ``metric_name → value (in millions USD)``.
    """

    return get_all_var_metrics_for_category_year(category_name, year)


@_make_tool
def get_exposure_tool(category_id: int, year_id: int) -> float:  # noqa: D401
    """Return the (irrelevant) *exposure* figure for a category/year pair.

    This value is **not** required to solve the main VaR question but is
    provided to increase the tool-selection complexity for agents.

    Args:
        category_id: Primary-key id of the risk category.
        year_id: Primary-key id of the fiscal year.

    Returns:
        The average exposure (numeric, millions USD) for the specified
        category/year combination.
    """

    return get_exposure(category_id, year_id)

###############################################################################
# Public export expected by agent_runner.py
###############################################################################

TOOLS = [
    get_risk_category_id_tool,
    get_fiscal_year_id_tool,
    get_var_value_tool,
    list_risk_categories_tool,
    list_available_metrics_tool,
    get_all_var_metrics_for_category_year_tool,
    get_exposure_tool,  # deliberate distraction tool
]
