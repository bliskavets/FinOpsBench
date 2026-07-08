from __future__ import annotations

# -----------------------------------------------------------------------------
# Tool-proxy module – exposes the *exact* same helpers that exist in
# ``tools_augmented.py`` but in the JSON-schema format expected by the
# HuggingFace *smolagents* library.  The agent_runner.py script simply imports
# the list `TOOLS` from this module and passes it to ``ToolCallingAgent``.
# -----------------------------------------------------------------------------

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_available_acquisitions,
    get_acquisition_id,
    get_financial_metric_value,
    list_all_asset_categories,
    get_category_id,
    get_allocation_amount,
    list_categories_for_acquisition,
    # "Distractor" helpers – still exposed so the list is identical
    get_average_allocation_for_category,
    get_most_recent_acquisition,
)

###############################################################################
# Core tools (needed for the optimal reasoning chain)
###############################################################################

@_make_tool
def list_available_acquisitions_tool() -> List[str]:
    """Return the names of all acquisitions stored in the synthetic database.

    Returns:
        List[str]: Acquisition names sorted alphabetically.
    """

    return list_available_acquisitions()


@_make_tool
def get_acquisition_id_tool(acquisition_name: str) -> Optional[int]:
    """Resolve *acquisition_name* to its internal identifier.

    Args:
        acquisition_name (str): Human-readable acquisition name.  Comparison is
            case-insensitive.

    Returns:
        Optional[int]: Internal ``acq_id`` if found, otherwise ``None``.
    """

    return get_acquisition_id(acquisition_name)


@_make_tool
def get_financial_metric_value_tool(acq_id: int, metric_name: str) -> Optional[float]:
    """Return the numeric value of a financial metric for the specified acquisition.

    Args:
        acq_id (int): Internal acquisition identifier.
        metric_name (str): Metric label (e.g. "total assets acquired").  Case-insensitive.

    Returns:
        Optional[float]: Metric value or ``None`` if the metric does not exist.
    """

    return get_financial_metric_value(acq_id, metric_name)


@_make_tool
def list_all_asset_categories_tool() -> List[str]:
    """List every asset category known to the system.

    Returns:
        List[str]: Category names sorted alphabetically.
    """

    return list_all_asset_categories()


@_make_tool
def get_category_id_tool(category_name: str) -> Optional[int]:
    """Look up the internal identifier of an asset category.

    Args:
        category_name (str): Category label (case-insensitive).

    Returns:
        Optional[int]: ``cat_id`` if the category exists, else ``None``.
    """

    return get_category_id(category_name)


@_make_tool
def get_allocation_amount_tool(acq_id: int, cat_id: int) -> Optional[float]:
    """Return the allocation amount for *(acq_id, cat_id)*.

    Args:
        acq_id (int): Acquisition identifier.
        cat_id (int): Category identifier.

    Returns:
        Optional[float]: Allocation amount or ``None`` if no allocation exists.
    """

    return get_allocation_amount(acq_id, cat_id)


@_make_tool
def list_categories_for_acquisition_tool(acq_id: int) -> List[str]:
    """Return all asset categories that have allocations for the given acquisition.

    Args:
        acq_id (int): Acquisition identifier.

    Returns:
        List[str]: Category names (alphabetical).
    """

    return list_categories_for_acquisition(acq_id)

###############################################################################
# Distractor / supplementary tools – still exposed to mirror tools_augmented
###############################################################################

@_make_tool
def get_average_allocation_for_category_tool(category_name: str) -> Optional[float]:
    """Compute the average allocation across *all* acquisitions for a category.

    Args:
        category_name (str): Category label (case-insensitive).

    Returns:
        Optional[float]: Average allocation amount or ``None`` if unavailable.
    """

    return get_average_allocation_for_category(category_name)


@_make_tool
def get_most_recent_acquisition_tool() -> Optional[str]:
    """Return the most recently dated acquisition in the database.

    Returns:
        Optional[str]: Acquisition name or ``None`` when DB is empty.
    """

    return get_most_recent_acquisition()

###############################################################################
# Public list imported by agent_runner.py
###############################################################################

TOOLS = [
    list_available_acquisitions_tool,
    get_acquisition_id_tool,
    get_financial_metric_value_tool,
    list_all_asset_categories_tool,
    get_category_id_tool,
    get_allocation_amount_tool,
    list_categories_for_acquisition_tool,
    # Distractors – keep order but they are optional for correct answer
    get_average_allocation_for_category_tool,
    get_most_recent_acquisition_tool,
]
