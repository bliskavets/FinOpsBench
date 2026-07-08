from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Public, *smolagents*-compatible wrappers around the helper functions defined
in ``tools_augmented.py``.

The module re-exports those helpers as proper *smolagents* tools (using the
``@smolagents.tools.tool`` decorator) and publishes them via the ``TOOLS``
list so that *agent_runner.py* can import and pass them to the LLM agent.
"""

from typing import List, Optional

# ---------------------------------------------------------------------------
# Business-logic helpers from our domain toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_entity_id_by_name,
    get_metric_value,
    compute_roi,
    format_percentage,
    list_all_entities,
    get_entity_type,
    list_date_labels_for_year,
)

# ---------------------------------------------------------------------------
# Import the decorator that turns a function into a *smolagents* tool.
# Provide a graceful fallback when the library is missing (static analysis).
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # pragma: no cover
except ImportError:  # pragma: no cover – keep module importable without lib

    def _make_tool(func):  # type: ignore[override]
        """Fallback decorator that simply returns *func* unchanged."""

        return func

###############################################################################
# 1️⃣  Core tools – essential to solve the ROI task
###############################################################################


@_make_tool
def get_entity_id_by_name_tool(name: str) -> Optional[int]:
    """Translate an entity *name* to its internal numeric identifier.

    Args:
        name: Full entity name **exactly** as stored in the database, e.g.
              ``"O'Reilly Automotive Inc."``.

    Returns:
        The numeric primary-key (``entity_id``) representing *name* inside the
        database, or ``None`` when the entity is not present.
    """

    return get_entity_id_by_name(name)


@_make_tool
def get_metric_value_tool(entity_id: int, date_label: str, metric: str) -> Optional[float]:
    """Fetch a *metric* value for a specific entity and report-date.

    Args:
        entity_id: Internal numeric identifier of the entity (obtained via
            :pyfunc:`get_entity_id_by_name_tool`).
        date_label: Date label exactly as stored in the DB – for example
            ``"december 31 , 2011"``.
        metric: Metric column to retrieve, e.g. ``"cumulative_total_return"``.

    Returns:
        The numeric metric value if found, otherwise ``None``.
    """

    return get_metric_value(entity_id, date_label, metric)


@_make_tool
def compute_roi_tool(start_value: float, end_value: float) -> float:
    """Compute the *raw* ROI percentage between two numeric values.

    Args:
        start_value: Value of the investment at the **start** date.
        end_value: Value of the investment at the **end** date.

    Returns:
        ROI expressed as a float – e.g. *32.0* means a 32 % return.
    """

    return compute_roi(start_value, end_value)


@_make_tool
def format_percentage_tool(value: float) -> str:
    """Format a numeric percentage to the nearest whole number followed by "%".

    Args:
        value: ROI as a float (e.g. ``32.0``).

    Returns:
        A human-readable percentage string such as ``"32%"``.
    """

    return format_percentage(value)

###############################################################################
# 2️⃣  Supplementary / distraction tools – not required but exposed
###############################################################################


@_make_tool
def list_all_entities_tool() -> List[str]:
    """Return the names of **all** entities stored in the synthetic database.

    Args:
        None

    Returns:
        Alphabetically-sorted list of full entity names.
    """

    return list_all_entities()


@_make_tool
def get_entity_type_tool(name: str) -> Optional[str]:
    """Identify whether *name* is stored as a ``"company"`` or an ``"index"``.

    Args:
        name: Full entity name whose type is requested, exactly matching the
              value in the database.

    Returns:
        The string ``"company"`` or ``"index"``; returns ``None`` if *name* is
        absent from the database.
    """

    return get_entity_type(name)


@_make_tool
def list_date_labels_for_year_tool(year: int) -> List[str]:
    """Retrieve every stored *date_label* that falls within a given calendar year.

    Args:
        year: Four-digit calendar year – for example ``2011``.

    Returns:
        Chronologically-sorted list of date-label strings belonging to *year*.
    """

    return list_date_labels_for_year(year)

###############################################################################
# 3️⃣  TOOLS list – what agent_runner.py expects to import
###############################################################################

TOOLS = [
    get_entity_id_by_name_tool,
    get_metric_value_tool,
    compute_roi_tool,
    format_percentage_tool,
    list_all_entities_tool,
    get_entity_type_tool,
    list_date_labels_for_year_tool,
]
