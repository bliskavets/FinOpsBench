from __future__ import annotations

"""tool_proxy.py – Expose the domain-specific helpers from *tools_augmented.py*
   as smolagents-compatible callable tools.

   The list ``TOOLS`` is imported by *agent_runner.py* to wire the LLM agent to
   these capabilities.  Each wrapper only calls through to its counterpart in
   *tools_augmented.py* but carries a clean, Google-style docstring so that the
   language model is aware of the exact interface.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying business-logic helpers (already implemented and tested)
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_metric_name as _resolve_metric_name,
    get_metric_value as _get_metric_value,
    compute_change as _compute_change,
    list_all_metric_aliases as _list_all_metric_aliases,
    list_business_units as _list_business_units,
    get_unit_metric_value as _get_unit_metric_value,
)

###############################################################################
# Public tool wrappers – each decorated with @_make_tool
###############################################################################


@_make_tool
def resolve_metric_name_tool(name_or_alias: str) -> Optional[int]:
    """Resolve a metric *name* or *alias* to its internal identifier.

    Args:
        name_or_alias: Canonical metric name **or** any registered alias.

    Returns:
        The unique ``metric_id`` if the string can be resolved, otherwise
        ``None``.
    """
    return _resolve_metric_name(name_or_alias)


@_make_tool
def get_metric_value_tool(metric_id: int, year: int) -> Optional[int]:
    """Fetch the amount (in millions of USD) for a metric and year.

    Args:
        metric_id: Internal identifier obtained via ``resolve_metric_name_tool``.
        year: Calendar year (e.g., 2008 or 2009).

    Returns:
        Amount in millions of dollars, or ``None`` if the record is absent.
    """
    return _get_metric_value(metric_id, year)


@_make_tool
def compute_change_tool(new_value: int, old_value: int) -> int:
    """Return the arithmetic difference ``new_value - old_value``.

    Args:
        new_value: Later-period value (e.g., 2009 figure).
        old_value: Earlier-period value (e.g., 2008 figure).

    Returns:
        The computed change; a negative result denotes a decrease.
    """
    return _compute_change(new_value, old_value)


# --------------------------- Supplementary / distractor tools --------------

@_make_tool
def list_all_metric_aliases_tool(metric_id: int) -> List[str]:
    """List every alias registered for a metric (mostly noise).

    Args:
        metric_id: Internal identifier of the metric in question.

    Returns:
        A list containing all aliases associated with the metric.
    """
    return _list_all_metric_aliases(metric_id)


@_make_tool
def list_business_units_tool() -> List[str]:
    """Return names of all business units (pure distractor).

    Returns:
        List of business-unit names stored in the database.
    """
    return _list_business_units()


@_make_tool
def get_unit_metric_value_tool(unit_name: str, metric_id: int, year: int) -> Optional[int]:
    """Retrieve a metric value for a specific business unit and year.

    Args:
        unit_name: Name of the business unit (case-insensitive).
        metric_id: Internal identifier for the metric.
        year: Calendar year of interest.

    Returns:
        Amount in millions of USD if present, otherwise ``None``.
    """
    return _get_unit_metric_value(unit_name, metric_id, year)


###############################################################################
# Aggregate all callable tool objects – order does not matter but we preserve
# a logical grouping.
###############################################################################

TOOLS = [
    resolve_metric_name_tool,
    get_metric_value_tool,
    compute_change_tool,
    list_all_metric_aliases_tool,
    list_business_units_tool,
    get_unit_metric_value_tool,
]
