from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the domain-specific utility functions contained in *tools_augmented.py*
as *smolagents* compatible Tool objects so that they can be consumed by
``agent_runner.py``.

Every public function below is wrapped with the ``@tool`` decorator provided
by *smolagents* which converts a plain Python callable into a *Tool* instance.
The list named ``TOOLS`` – imported by ``agent_runner.py`` – contains all such
Tool objects.
"""

from typing import List, Dict, Any, Optional

from tools_augmented import (
    list_unit_types,
    get_unit_class_id,
    list_redemption_event_ids,
    get_redemption_event_details,
    # Distractors – included for completeness
    get_par_value_per_unit,
    get_average_redeemed_par_value,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Core tools required to answer the target question
###############################################################################


@_make_tool
def list_unit_types_tool() -> List[str]:
    """Return every *unit_type* that exists in the database (alphabetically).

    Returns:
        List[str]: The sorted list of unit_type values.
    """

    return list_unit_types()


@_make_tool
def get_unit_class_id_tool(unit_type: str) -> Optional[int]:
    """Convert a human-readable *unit_type* label to its internal identifier.

    Args:
        unit_type (str): Case-insensitive label of the unit class.

    Returns:
        Optional[int]: Primary-key id if found, else ``None``.
    """

    return get_unit_class_id(unit_type)


@_make_tool
def list_redemption_event_ids_tool(
    unit_class_id: int,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> List[int]:
    """List redemption-event ids for a given unit class.

    Args:
        unit_class_id (int): FK to *unit_class.id*.
        start_date (str, optional): ISO date ``YYYY-MM-DD``; include events on
            or after this date.
        end_date (str, optional): ISO date ``YYYY-MM-DD``; include events on or
            before this date.

    Returns:
        List[int]: Matching redemption_event ids ordered by date.
    """

    return list_redemption_event_ids(
        unit_class_id,
        start_date=start_date,
        end_date=end_date,
    )


@_make_tool
def get_redemption_event_details_tool(event_id: int) -> Dict[str, Any]:
    """Fetch all stored attributes for a single redemption event.

    Args:
        event_id (int): Primary-key id of the redemption_event.

    Returns:
        Dict[str, Any]: Mapping with keys
            ``unit_class_id``, ``redemption_date``, ``units_redeemed``,
            ``par_value_redeemed_millions``, and ``redemption_method``.
    """

    return get_redemption_event_details(event_id)

###############################################################################
# Supplementary / distraction tools – not required for the optimal route
###############################################################################


@_make_tool
def get_par_value_per_unit_tool(unit_type: str) -> Optional[float]:
    """Return the par value per single unit (USD thousands).

    Args:
        unit_type (str): Label of the unit class.

    Returns:
        Optional[float]: Par value per unit, or ``None`` if unknown.
    """

    return get_par_value_per_unit(unit_type)


@_make_tool
def get_average_redeemed_par_value_tool(category: str) -> Optional[float]:
    """Compute the average par value (in millions) for all events in a category.

    Args:
        category (str): e.g., "preferred", "downreit".

    Returns:
        Optional[float]: Average par value redeemed, or ``None``.
    """

    return get_average_redeemed_par_value(category)

###############################################################################
# Public export expected by agent_runner.py
###############################################################################

TOOLS = [
    list_unit_types_tool,
    get_unit_class_id_tool,
    list_redemption_event_ids_tool,
    get_redemption_event_details_tool,
    get_par_value_per_unit_tool,
    get_average_redeemed_par_value_tool,
]
