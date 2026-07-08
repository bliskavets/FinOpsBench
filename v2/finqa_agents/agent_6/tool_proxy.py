from __future__ import annotations

"""tool_proxy.py

Expose the tool-wrapped callables (decorated with `smolagents.tools.tool`) that
mirror the functions contained in `tools_augmented.py`.  A list called `TOOLS`
is exported so that `agent_runner.py` can import and pass it directly to a
`ToolCallingAgent` instance.

All wrappers include explicit type annotations **and** fully-specified
Google-style docstrings, because `smolagents` parses the docstring to build the
JSON schema used for tool calls.  Omitting an *Args* block for parameters will
cause a `DocstringParsingException` – the root cause of the earlier crash.
"""

from typing import Any, Dict, List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_all_amortisation_periods_for_category,
    get_average_period_for_category,
    get_category_id,
    get_max_amortisation_period_for_category,
    get_total_amount_for_acquisition,
    get_total_amount_for_category,
    list_all_acquisitions,
    list_all_intangible_categories,
    list_intangibles_for_category,
)

###############################################################################
# Wrapper functions – each registered as a *tool* via @_make_tool            #
###############################################################################


@_make_tool
def list_all_intangible_categories_tool() -> List[str]:  # noqa: D401
    """Return every intangible category present in the database.

    Args:
    Returns:
        List[str]: Sorted list such as ``["customer_related", "network_location", …]``.
    """

    return list_all_intangible_categories()


@_make_tool
def get_category_id_tool(category_name: str) -> int:  # noqa: D401
    """Translate a human-readable category name to its internal numeric id.

    Args:
        category_name: For example ``"customer_related"``.

    Returns:
        int: Primary-key id for the category in the DB.
    """

    return get_category_id(category_name)


@_make_tool
def list_all_acquisitions_tool() -> List[str]:  # noqa: D401
    """Return the list of acquisition identifiers stored in the database.

    Args:
    Returns:
        List[str]: Something like ``["MX_MAIN", "MX_SECONDARY", …]``.
    """

    return list_all_acquisitions()


@_make_tool
def get_total_amount_for_acquisition_tool(acquisition_id: str) -> float:  # noqa: D401
    """Total intangible amount (USD millions) for a given acquisition.

    Args:
        acquisition_id: Acquisition identifier such as ``"MX_MAIN"``.

    Returns:
        float: Aggregate amount in USD millions.
    """

    return get_total_amount_for_acquisition(acquisition_id)


@_make_tool
def get_total_amount_for_category_tool(category_name: str) -> float:  # noqa: D401
    """Aggregate *amount_million* over **all acquisitions** for a category.

    Args:
        category_name: Intangible category, e.g. ``"network_location"``.

    Returns:
        float: Amount in USD millions.
    """

    return get_total_amount_for_category(category_name)


@_make_tool
def get_all_amortisation_periods_for_category_tool(category_name: str) -> List[int]:  # noqa: D401
    """List distinct amortisation periods (years) recorded for a category.

    Args:
        category_name: Intangible category.

    Returns:
        List[int]: Sorted unique periods.
    """

    return get_all_amortisation_periods_for_category(category_name)


@_make_tool
def get_max_amortisation_period_for_category_tool(category_name: str) -> int:  # noqa: D401
    """Return the *longest* amortisation period applicable to the category.

    Args:
        category_name: Intangible category.

    Returns:
        int: Period in years.
    """

    return get_max_amortisation_period_for_category(category_name)


@_make_tool
def get_average_period_for_category_tool(category_name: str) -> float:  # noqa: D401
    """Return the *average* amortisation period for a category (distractor tool).

    Args:
        category_name: Intangible category.

    Returns:
        float: Mean period in years.
    """

    return get_average_period_for_category(category_name)


@_make_tool
def list_intangibles_for_category_tool(category_name: str) -> List[Dict[str, Any]]:  # noqa: D401
    """Return verbose per-record details for intangibles in a category.

    Args:
        category_name: Intangible category.

    Returns:
        List[Dict[str, Any]]: Each dict contains ``acquisition_id``,
        ``amount_million`` and ``years`` keys.
    """

    return list_intangibles_for_category(category_name)

###############################################################################
# Exported list of tools                                                     #
###############################################################################

TOOLS = [
    list_all_intangible_categories_tool,
    get_category_id_tool,
    list_all_acquisitions_tool,
    get_total_amount_for_acquisition_tool,
    get_total_amount_for_category_tool,
    get_all_amortisation_periods_for_category_tool,
    get_max_amortisation_period_for_category_tool,
    get_average_period_for_category_tool,
    list_intangibles_for_category_tool,
]
