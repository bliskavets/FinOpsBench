from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the augmented-finance helper functions as *smolagents* compatible
`Tool` objects so that `agent_runner.py` can build a `ToolCallingAgent`
without importing the full agent implementation.

Each wrapper function is decorated with `@smolagents.tools.tool`, which
expects a well-formed docstring: every argument appearing in the function
signature **must** be documented inside an ``Args:`` section so that
*smolagents* can auto-generate the JSON schema that is sent to the LLM.
"""

from typing import Dict, List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_category_id_by_name,
    get_category_basic_info,
    list_available_metrics,
    fetch_metric_value,
    compute_straight_line_amortization_percentage,
    get_tangible_asset_depreciation_rate,
)

###############################################################################
# Core tools                                                                  #
###############################################################################


@_make_tool
def get_category_id_by_name_tool(display_name: str) -> int:  # noqa: D401
    """Return the internal numeric *category_id* for an intangible-asset class.

    Args:
        display_name: Human-readable asset-class name (e.g. "purchased technology").

    Returns:
        The integer identifier used inside the synthetic finance database.
    """

    return get_category_id_by_name(display_name)


@_make_tool
def get_category_basic_info_tool(category_id: int) -> Dict[str, str]:  # noqa: D401
    """Return basic descriptive information for an intangible-asset *category_id*.

    Args:
        category_id: Identifier obtained from ``get_category_id_by_name_tool``.

    Returns:
        A dictionary with keys ``display_name``, ``category_code`` and
        ``asset_family``.
    """

    return get_category_basic_info(category_id)


@_make_tool
def list_available_metrics_tool(category_id: int) -> List[str]:  # noqa: D401
    """List all metric names stored for the supplied *category_id*.

    Args:
        category_id: Internal identifier of the intangible-asset category whose
            metrics you wish to enumerate.

    Returns:
        A list of metric-name strings (e.g. "weighted_average_useful_life_years").
    """

    return list_available_metrics(category_id)


@_make_tool
def fetch_metric_value_tool(
    category_id: int,
    metric_name: str,
    fiscal_year: Optional[int] = None,
) -> float:
    """Fetch a numeric metric value for a given *category / metric* combination.

    Args:
        category_id: Internal category identifier (from
            ``get_category_id_by_name_tool``).
        metric_name: Metric key such as ``"weighted_average_useful_life_years"``.
        fiscal_year: Optional fiscal year filter.  If ``None`` (default), the
            most recent entry is returned.

    Returns:
        The metric value as a ``float``.
    """

    return fetch_metric_value(category_id, metric_name, fiscal_year)


@_make_tool
def compute_straight_line_amortization_percentage_tool(useful_life_years: float) -> str:  # noqa: E501
    """Convert *useful_life_years* into the average annual amortisation %.

    Args:
        useful_life_years: The asset's useful life measured in years (must be
            positive).

    Returns:
        A percentage string rounded to one decimal place followed by a percent
        sign, e.g. ``"16.7%"``.
    """

    return compute_straight_line_amortization_percentage(useful_life_years)

###############################################################################
# Supplementary / distraction tool                                            #
###############################################################################


@_make_tool
def get_tangible_asset_depreciation_rate_tool(asset_type: str) -> str:  # noqa: D401
    """Return the straight-line depreciation rate for a tangible *asset_type*.

    This is a *red-herring* tool not required for the optimal solution but is
    exposed to increase task complexity.

    Args:
        asset_type: Tangible asset class such as "machinery", "buildings",
            "vehicles", etc.

    Returns:
        Depreciation rate formatted as a percentage string, e.g. ``"12.5%"``.
    """

    return get_tangible_asset_depreciation_rate(asset_type)

###############################################################################
# Collection consumed by `agent_runner.py`                                    #
###############################################################################

TOOLS = [
    get_category_id_by_name_tool,
    get_category_basic_info_tool,
    list_available_metrics_tool,
    fetch_metric_value_tool,
    compute_straight_line_amortization_percentage_tool,
    get_tangible_asset_depreciation_rate_tool,
]
