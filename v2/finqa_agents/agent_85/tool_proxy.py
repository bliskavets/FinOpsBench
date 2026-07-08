from __future__ import annotations

"""Tool proxy exposing the augmented finance helpers to *smolagents*.

The agent_runner.py script expects a module-level variable called ``TOOLS``
containing a list of *smolagents*-compatible callables.  Each callable wraps
one of the domain-specific helper functions defined in ``tools_augmented.py``.
"""

from typing import List

from tools_augmented import (
    list_reporting_units,
    get_reporting_unit_id,
    get_goodwill_for_unit,
    get_company_metric,
    compute_percentage,
    get_intangible_asset_value,
)

# ---------------------------------------------------------------------------
# Import the @_make_tool decorator.  If smolagents is unavailable we fall back
# to a NO-OP decorator so that the file remains importable in offline runs.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover
    def _make_tool(fn):  # type: ignore
        return fn


@_make_tool
def list_reporting_units_tool() -> List[str]:  # noqa: D401
    """Return all reporting-unit names stored in the finance database.

    Returns:
        List[str]: Alphabetically sorted list of reporting-unit names.
    """

    return list_reporting_units()


@_make_tool
def get_reporting_unit_id_tool(unit_name: str) -> int:  # noqa: D401
    """Translate a human-readable *unit_name* into its numeric identifier.

    Args:
        unit_name (str): Name of the reporting unit (case-insensitive), e.g.
            "Market Making".

    Returns:
        int: Primary-key id of the reporting unit, or **-1** if not found.
    """

    return get_reporting_unit_id(unit_name)


@_make_tool
def get_goodwill_for_unit_tool(unit_id: int, year: int) -> float:  # noqa: D401
    """Fetch goodwill allocated to a specific reporting unit for a given year.

    Args:
        unit_id (int): Numeric identifier obtained via
            ``get_reporting_unit_id_tool``.
        year (int): Fiscal year of interest (e.g. 2012).

    Returns:
        float: Goodwill amount in **millions of USD**. Returns *0.0* if no
            record exists.
    """

    return get_goodwill_for_unit(unit_id, year)


@_make_tool
def get_company_metric_tool(metric_name: str, year: int) -> float:  # noqa: D401
    """Return a company-level metric (in millions of USD) for the given year.

    Args:
        metric_name (str): Metric label, e.g. "total_goodwill", "total_assets".
        year (int): Fiscal year.

    Returns:
        float: Metric value in millions of USD, or *0.0* if absent.
    """

    return get_company_metric(metric_name, year)


@_make_tool
def compute_percentage_tool(part: float, whole: float, decimal_places: int = 0) -> str:  # noqa: E501
    """Compute ``part / whole × 100`` and format as a percentage string.

    Args:
        part (float): Numerator value.
        whole (float): Denominator value.
        decimal_places (int, optional): Number of decimal places to include.
            Defaults to **0** (nearest integer).

    Returns:
        str: Percentage string with a trailing "%" sign (e.g. "7%", "7.3%").
    """

    return compute_percentage(part, whole, decimal_places)


@_make_tool
def get_intangible_asset_value_tool(unit_id: int, asset_type: str) -> float:  # noqa: D401
    """Return the carrying value of a specified intangible asset.

    Note: This tool is not required for the target question but is exposed to
    broaden the agent's action space.

    Args:
        unit_id (int): Reporting-unit identifier.
        asset_type (str): Intangible asset type (e.g. "Trademark").

    Returns:
        float: Carrying value in millions of USD, or *0.0* if unavailable.
    """

    return get_intangible_asset_value(unit_id, asset_type)


# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_reporting_units_tool,
    get_reporting_unit_id_tool,
    get_goodwill_for_unit_tool,
    get_company_metric_tool,
    compute_percentage_tool,
    get_intangible_asset_value_tool,
]
