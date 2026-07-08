from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
A thin proxy layer that exposes the raw helpers found in *tools_augmented.py*
through the `@_make_tool` decorator supplied by Hugging-Face's **smolagents**
library.  The decorated callables are collected into the public ``TOOLS`` list
so that external runners (e.g. *agent_runner.py*) can import and pass them to
`ToolCallingAgent`.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level helpers coming from our synthetic finance DB toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_entities,
    search_entities,
    get_aliases,
    list_return_series,
    get_series_years,
    get_return_value,
    get_sector,
    compare_latest_returns,
)

###############################################################################
# Decorated wrappers – the smolagents ``@tool`` decorator introspects a
# function's signature *and* its Google-style docstring to build the JSON
# schema.  Therefore every argument and the return value are documented.
###############################################################################

@_make_tool
def list_all_entities_tool() -> List[str]:
    """Return every canonical entity name contained in the finance database.

    Returns:
        List[str]: A list with the canonical names of all entities.
    """

    return list_all_entities()


@_make_tool
def search_entities_tool(keyword: str) -> List[str]:
    """Fuzzy-search entities whose canonical name or any alias matches *keyword*.

    Args:
        keyword (str): Sub-string to look for (case-insensitive).

    Returns:
        List[str]: Canonical entity names that match the keyword.
    """

    return search_entities(keyword)


@_make_tool
def get_aliases_tool(entity_name: str) -> List[str]:
    """Return all stored aliases for *entity_name*.

    Args:
        entity_name (str): Canonical name of the entity.

    Returns:
        List[str]: A list of alias strings.  Empty list if none exist.
    """

    return get_aliases(entity_name)


@_make_tool
def list_return_series_tool(entity_name: str) -> List[str]:
    """List all return-series identifiers tracked for *entity_name*.

    Args:
        entity_name (str): Canonical name of the entity.

    Returns:
        List[str]: Series identifiers (e.g. '5y_cumulative_total_return').
    """

    return list_return_series(entity_name)


@_make_tool
def get_series_years_tool(entity_name: str, series_name: str) -> List[int]:
    """Return the fiscal years for which data is available.

    Args:
        entity_name (str): Canonical name of the entity.
        series_name (str): Identifier of the return series.

    Returns:
        List[int]: Sorted list of years with observations.
    """

    return get_series_years(entity_name, series_name)


@_make_tool
def get_return_value_tool(entity_name: str, series_name: str, year: int) -> float:
    """Fetch a single numeric observation.

    Args:
        entity_name (str): Canonical name of the entity.
        series_name (str): Identifier of the return series.
        year (int): Fiscal year of interest.

    Returns:
        float: Numeric return value (relative to an initial $100 investment).
    """

    return get_return_value(entity_name, series_name, year)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not necessary for the optimal answer
# ---------------------------------------------------------------------------

@_make_tool
def get_sector_tool(entity_name: str) -> Optional[str]:
    """Return the sector classification for company entities (indices → None).

    Args:
        entity_name (str): Canonical company name.

    Returns:
        Optional[str]: Sector string, or ``None`` for indices / unknown.
    """

    return get_sector(entity_name)


@_make_tool
def compare_latest_returns_tool(entity1: str, entity2: str) -> float:
    """Compute the difference in the latest common year for the default series.

    Args:
        entity1 (str): Canonical name of the first entity.
        entity2 (str): Canonical name of the second entity.

    Returns:
        float: Numerical difference (entity1 − entity2).
    """

    return compare_latest_returns(entity1, entity2)


# ---------------------------------------------------------------------------
# Public registry expected by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_entities_tool,
    search_entities_tool,
    get_aliases_tool,
    list_return_series_tool,
    get_series_years_tool,
    get_return_value_tool,
    # extra helpers (decoys)
    get_sector_tool,
    compare_latest_returns_tool,
]
