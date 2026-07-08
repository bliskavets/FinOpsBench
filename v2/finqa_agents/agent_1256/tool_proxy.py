from __future__ import annotations

"""tool_proxy.py – smolagents-compatible wrapper around *tools_augmented.py*
--------------------------------------------------------------------------
This file exposes the domain helpers defined in *tools_augmented.py* as
smolagents tools.  The agent_runner.py script simply imports the `TOOLS` list
below and passes it to ``ToolCallingAgent``.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers (already implemented) – we just re-export them
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_entity_id_by_name,
    get_tier1_common_basel_i,
    get_aoci_adjustments_afs_pension_opeb,
    compute_percentage,
    list_metric_codes,
    get_all_adjustments,
)

# ---------------------------------------------------------------------------
# Wrap each helper with @_make_tool so *smolagents* can discover it.
# Each docstring *must* describe all parameters for the JSON schema generator.
# ---------------------------------------------------------------------------


@_make_tool
def get_entity_id_by_name_tool(entity_name: str) -> int:
    """Return the internal ``entity_id`` for a given company name.

    Args:
        entity_name: Full legal name of the company as stored in the database
            (e.g., "JPMorgan Chase & Co.").

    Returns:
        Integer primary-key identifier associated with the company.
    """
    return get_entity_id_by_name(entity_name)


@_make_tool
def get_tier1_common_basel_i_tool(entity_name: str, year: int) -> float:
    """Fetch Tier 1 Common capital under Basel I rules.

    Args:
        entity_name: Company name (e.g., "JPMorgan Chase & Co.").
        year: Fiscal year for which the metric is requested (e.g., ``2012``).

    Returns:
        Tier 1 Common capital amount for the specified company/year.
    """
    return get_tier1_common_basel_i(entity_name, year)


@_make_tool
def get_aoci_adjustments_afs_pension_opeb_tool(entity_name: str, year: int) -> float:
    """Retrieve the AOCI adjustment for AFS securities & pension/OPEB plans.

    Args:
        entity_name: Company name whose adjustment value is requested.
        year: Fiscal year of interest (e.g., ``2012``).

    Returns:
        Numeric value of the specified AOCI adjustment.
    """
    return get_aoci_adjustments_afs_pension_opeb(entity_name, year)


@_make_tool
def compute_percentage_tool(part: float, whole: float, decimals: int = 1) -> str:
    """Compute ``part / whole`` as a percentage string.

    Args:
        part: Numerator of the fraction.
        whole: Denominator of the fraction (must be non-zero).
        decimals: Number of decimal places to round the result to (default ``1``).

    Returns:
        Percentage formatted as a string (e.g., "2.9%").
    """
    return compute_percentage(part, whole, decimals)


# ---------------- Supplementary / exploration tools ------------------------


@_make_tool
def list_metric_codes_tool(entity_name: str, year: int) -> List[str]:
    """List all capital-metric codes for a company in a given year.

    Args:
        entity_name: Company whose metrics should be listed.
        year: Fiscal year to inspect.

    Returns:
        List of metric-code strings found for the entity/year combination.
    """
    return list_metric_codes(entity_name, year)


@_make_tool
def get_all_adjustments_tool(entity_name: str, year: int, adjustment_type: str) -> List[Tuple[str, float]]:
    """Return all adjustment components & values for a given type.

    Args:
        entity_name: Company whose adjustments should be retrieved.
        year: Fiscal year to inspect.
        adjustment_type: Adjustment category to filter by (e.g., "AOCI").

    Returns:
        A list of ``(component, value)`` tuples matching the criteria.
    """
    return get_all_adjustments(entity_name, year, adjustment_type)

# ---------------------------------------------------------------------------
# Registry consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    get_entity_id_by_name_tool,
    get_tier1_common_basel_i_tool,
    get_aoci_adjustments_afs_pension_opeb_tool,
    compute_percentage_tool,
    list_metric_codes_tool,
    get_all_adjustments_tool,
]
