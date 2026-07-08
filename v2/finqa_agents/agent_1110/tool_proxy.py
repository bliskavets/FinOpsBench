from __future__ import annotations

"""tool_proxy.py – exposes the *real* helper functions from `tools_augmented.py`
via the @_make_tool decorator so that HuggingFace *smolagents* can discover and
invoke them.  The module defines a single public symbol – `TOOLS` – which is a
list holding all wrapped tool callables.  `agent_runner.py` imports this list
when constructing the `ToolCallingAgent`.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Original helper implementations – these talk to the synthetic database
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_metric_names,
    list_aliases_for_metric,
    resolve_to_metric_id,
    get_value_by_metric_id,
    get_metric_value,
    compute_ratio,
)

###############################################################################
# Wrapper layer – decorate helpers so that *smolagents* can call them
###############################################################################


@_make_tool
def list_all_metric_names_tool() -> List[str]:
    """Return every canonical metric name present in the warehouse."""
    return list_all_metric_names()


@_make_tool
def list_aliases_for_metric_tool(metric_name: str) -> List[str]:
    """List all aliases that map to the given canonical metric name.

    Args:
        metric_name: Canonical metric name (case-insensitive).

    Returns:
        A list of alias strings.
    """
    return list_aliases_for_metric(metric_name)


@_make_tool
def resolve_to_metric_id_tool(name_or_alias: str) -> int:
    """Resolve a canonical metric *name* **or** any *alias* to its numeric id.

    Args:
        name_or_alias: Canonical name or alias referring to a metric.

    Returns:
        Internal ``metric_id`` (integer).
    """
    mid = resolve_to_metric_id(name_or_alias)
    if mid is None:
        raise ValueError(f"Cannot resolve '{name_or_alias}' to a metric id.")
    return mid


@_make_tool
def get_value_by_metric_id_tool(year: int, metric_id: int) -> float:
    """Fetch the numeric value for ``metric_id`` in the specified ``year``.

    Args:
        year: Fiscal / calendar year (e.g. 2003).
        metric_id: Identifier obtained via ``resolve_to_metric_id_tool``.

    Returns:
        Numeric value stored in the database.
    """
    return get_value_by_metric_id(year, metric_id)


@_make_tool
def get_metric_value_tool(year: int, name_or_alias: str) -> float:
    """Convenience wrapper to retrieve a metric via name **or** alias.

    Args:
        year: Fiscal / calendar year (e.g. 2003).
        name_or_alias: Canonical metric name or any alias.

    Returns:
        Numeric value stored in the database.
    """
    return get_metric_value(year, name_or_alias)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float, precision: int = 3) -> str:
    """Compute ``numerator / denominator`` rounded & pretty-printed.

    Args:
        numerator: Numerator value.
        denominator: Denominator value.
        precision: Decimal places to keep (default 3).

    Returns:
        Ratio as a trimmed string (e.g. "1.5").
    """
    return compute_ratio(numerator, denominator, precision)

# ---------------------------------------------------------------------------
# Public list of tools expected by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_metric_names_tool,
    list_aliases_for_metric_tool,
    resolve_to_metric_id_tool,
    get_value_by_metric_id_tool,
    get_metric_value_tool,
    compute_ratio_tool,
]
