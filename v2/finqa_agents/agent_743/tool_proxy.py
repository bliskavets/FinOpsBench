from __future__ import annotations

"""tool_proxy.py – exposes the domain helpers in ``tools_augmented.py`` as
*smolagents*-compatible tools.

The *only* thing that `agent_runner.py` needs from this module is a list named
``TOOLS`` that contains the wrapped tool objects.  Each wrapper below simply
forwards the call to the real implementation while providing a Google-style
Docstring that *smolagents* can use to auto-generate the JSON schema required
for tool calling.
"""

from typing import List, Optional, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the actual helper functions that talk to the SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_aliases,
    get_index_id_from_alias,
    get_canonical_name,
    get_years_for_index_id,
    get_yearly_value,
    get_quarterly_value,
    list_indices_by_category,
)

###############################################################################
# Wrapper functions – exposed as tools
###############################################################################


@_make_tool
def list_all_aliases_tool() -> List[str]:
    """Return every alias string recognised for any market index.

    Returns:
        List[str]: Alphabetically-sorted list of alias strings known to the
        system (e.g. ["KBW Bank Index", "S&P 500 Index", …]).
    """
    return list_all_aliases()


@_make_tool
def get_index_id_from_alias_tool(alias: str) -> Optional[int]:
    """Resolve a human-friendly alias to its internal numeric identifier.

    Args:
        alias: Free-text index name such as "KBW Bank Index".

    Returns:
        Optional[int]: The numeric *index_id* if the alias is known; otherwise
        ``None``.
    """
    return get_index_id_from_alias(alias)


@_make_tool
def get_canonical_name_tool(index_id: int) -> str:
    """Return the canonical database identifier for an index.

    Args:
        index_id: Internal numeric identifier returned by
            ``get_index_id_from_alias_tool``.

    Returns:
        str: Canonical name (e.g. "kbw_bank_index").
    """
    return get_canonical_name(index_id)


@_make_tool
def get_years_for_index_id_tool(index_id: int) -> List[int]:
    """List the calendar years for which yearly performance data exists.

    Args:
        index_id: Internal numeric identifier for the index.

    Returns:
        List[int]: Sorted list of calendar years (e.g. [2012, 2013, …]).
    """
    return get_years_for_index_id(index_id)


@_make_tool
def get_yearly_value_tool(index_id: int, year: int) -> float:
    """Return the cumulative-return value for a given year.

    Args:
        index_id: Internal numeric identifier for the index.
        year: Calendar year (e.g. 2015).

    Returns:
        float: The cumulative total-return figure (base year 2012 = 100).
    """
    return get_yearly_value(index_id, year)


@_make_tool
def get_quarterly_value_tool(index_id: int, year: int, quarter: int) -> float:
    """Return the quarterly performance figure (mostly a distraction).

    Args:
        index_id: Internal numeric identifier for the index.
        year: Calendar year.
        quarter: Quarter number (1–4).

    Returns:
        float: Quarterly return figure.
    """
    return get_quarterly_value(index_id, year, quarter)


@_make_tool
def list_indices_by_category_tool(category: str) -> List[Tuple[int, str]]:
    """Return indices that belong to a specific category.

    Args:
        category: Category label such as "financial" or "broad_market".

    Returns:
        List[Tuple[int, str]]: List of ``(index_id, canonical_name)`` tuples
        that match the requested category.
    """
    return list_indices_by_category(category)


###############################################################################
# Public export – list consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_all_aliases_tool,
    get_index_id_from_alias_tool,
    get_canonical_name_tool,
    get_years_for_index_id_tool,
    get_yearly_value_tool,
    get_quarterly_value_tool,  # included for parity with the full toolset
    list_indices_by_category_tool,
]

# Only the symbol below matters to the outside world.  Exposing more names is
# unnecessary and, in the case of the decorated objects, brittle because the
# decorator replaces the underlying function with a SimpleTool instance that
# no longer has ``__name__``.
__all__ = ["TOOLS"]