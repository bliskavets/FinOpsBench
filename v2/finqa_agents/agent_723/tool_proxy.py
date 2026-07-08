from __future__ import annotations

"""smolagents tool-wrapper layer.

This proxy exposes exactly the same helpers that exist in *tools_augmented.py*
wrapped with the `@tool` decorator expected by *smolagents*.  The objects in
`TOOLS` are what `agent_runner.py` will hand to the `ToolCallingAgent`.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# Domain-specific helpers ----------------------------------------------------
from tools_augmented import (
    list_all_intangible_categories,
    get_category_id,
    get_primary_name_for_category_id,
    list_stat_types_for_category,
    get_useful_life_stat,
    list_individual_assets_in_category,
)

###############################################################################
#                           Tool-wrapper functions                            #
###############################################################################

@_make_tool
def list_all_intangible_categories_tool() -> List[str]:
    """Return the *primary* names of every intangible-asset category stored in
    the synthetic finance database.

    Returns:
        List[str]: Canonical category names sorted alphabetically.
    """

    return list_all_intangible_categories()


@_make_tool
def get_category_id_tool(name_or_alias: str) -> Optional[int]:
    """Resolve *name_or_alias* (case-insensitive) to its internal numeric id.

    Args:
        name_or_alias: A category's canonical name or any recorded alias.
    Returns:
        The internal ``category_id`` when found, otherwise **None**.
    """

    return get_category_id(name_or_alias)


@_make_tool
def get_primary_name_for_category_id_tool(category_id: int) -> Optional[str]:
    """Return the canonical (primary) name corresponding to *category_id*.

    Args:
        category_id: Internal numeric identifier of the category.
    Returns:
        The canonical category name, or **None** if the id does not exist.
    """

    return get_primary_name_for_category_id(category_id)


@_make_tool
def list_stat_types_for_category_tool(category_id: int) -> List[str]:
    """List all statistic-type labels stored for *category_id*.

    Args:
        category_id: Internal numeric identifier of the category.
    Returns:
        List[str]: Statistic labels (e.g. ["median", "weighted_average" …]).
    """

    return list_stat_types_for_category(category_id)


@_make_tool
def get_useful_life_stat_tool(category_id: int, stat_type: str) -> Optional[int]:
    """Retrieve the number of *years* associated with a (category, stat_type).

    Args:
        category_id: Internal numeric identifier of the category.
        stat_type:   Statistic label (e.g. "weighted_average").
    Returns:
        Integer number of years, or **None** when the pair is absent.
    """

    return get_useful_life_stat(category_id, stat_type)


# -------------------------- Distraction / bonus tool -------------------------
@_make_tool
def list_individual_assets_in_category_tool(category_name: str) -> List[str]:
    """Return names of individual intangible assets belonging to *category_name*.

    This information is **not required** to answer the target question; it is
    provided merely as supplementary data that the agent might choose to ignore.

    Args:
        category_name: Canonical name (or alias) of the category.
    Returns:
        List[str]: Asset names sorted alphabetically.  Empty list when the
        category is unknown or has no assets.
    """

    return list_individual_assets_in_category(category_name)


###############################################################################
#                         Public export: TOOLS list                           #
###############################################################################

TOOLS = [
    list_all_intangible_categories_tool,
    get_category_id_tool,
    get_primary_name_for_category_id_tool,
    list_stat_types_for_category_tool,
    get_useful_life_stat_tool,
    list_individual_assets_in_category_tool,  # distraction
]
