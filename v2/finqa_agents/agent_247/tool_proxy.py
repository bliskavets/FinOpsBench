from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the domain-specific helpers located in *tools_augmented.py* as
JSON-schema compatible **smolagents** tools so that `agent_runner.py` can
import and use them.

The four public helpers we need are:
    1. find_indicator_id
    2. list_known_sources
    3. get_indicator_value
    4. compute_percent_change

Each helper is wrapped with the `@tool` decorator provided by the
`smolagents` package so that the Tool-Calling agent can invoke them through
function-calling.
"""

from typing import Dict, List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level helpers implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_indicator_id as _find_indicator_id,
    list_known_sources as _list_known_sources,
    get_indicator_value as _get_indicator_value,
    compute_percent_change as _compute_percent_change,
)

###############################################################################
# 🛠️  Wrapped tools                                                          #
###############################################################################

@_make_tool
def find_indicator_id_tool(name_or_alias: str) -> Optional[int]:
    """Return the internal *indicator_id* matching a name or any alias.

    Args:
        name_or_alias: Canonical name or one of its aliases
            (e.g. "risk-free interest rate", "rf rate").

    Returns:
        The corresponding ``indicator_id`` if found, otherwise ``None``.
    """

    return _find_indicator_id(name_or_alias)


@_make_tool
def list_known_sources_tool() -> List[Dict]:
    """List all data sources registered in the synthetic database.

    Returns:
        A list of dictionaries where every dict contains:
            * ``source_id``  – integer primary key
            * ``description`` – human-readable label
    """

    return _list_known_sources()


@_make_tool
def get_indicator_value_tool(indicator_id: int, year: int, source_id: int = 1) -> float:
    """Fetch the numeric *value* for a specific indicator / year / source.

    Args:
        indicator_id: Identifier obtained via ``find_indicator_id_tool``.
        year: Calendar year (e.g. 2004).
        source_id: Data source to query.  Defaults to ``1`` which represents
            the company's annual report table – the authoritative numbers.

    Returns:
        The requested numeric value (e.g. 4.60).
    """

    return _get_indicator_value(indicator_id, year, source_id)


@_make_tool
def compute_percent_change_tool(start_value: float, end_value: float) -> float:
    """Compute percentage change between *start_value* and *end_value*.

    Args:
        start_value: Base value.
        end_value: Final value.

    Returns:
        Percentage change expressed as a positive number for an increase and
        negative for a decrease.  Formula: ``((end_value - start_value) / start_value) * 100``.
    """

    return _compute_percent_change(start_value, end_value)


###############################################################################
# List of tools exposed to the agent                                         #
###############################################################################

TOOLS = [
    find_indicator_id_tool,
    list_known_sources_tool,
    get_indicator_value_tool,
    compute_percent_change_tool,
]
