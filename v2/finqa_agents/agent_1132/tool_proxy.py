from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions found in ``tools_augmented.py``
as *smolagents*-compatible tools.  Each helper is wrapped with the
``@_make_tool`` decorator; the wrapped callables are collected in the public
``TOOLS`` list which is what ``agent_runner.py`` expects to import.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    fetch_snapshot_id,
    list_asset_classes,
    fetch_component_amount,
    convert_unit,
    fetch_currency_rate,
)

###############################################################################
# Core task-relevant wrappers
###############################################################################


@_make_tool
def fetch_snapshot_id_tool(year: int, measurement: str) -> int:  # noqa: D401
    """Return the internal *snapshot_id* for a given year / measurement.

    Args:
        year: Calendar year (e.g. ``2013``).
        measurement: Snapshot qualifier such as ``"period_end"`` or
            ``"average"``.

    Returns:
        The integer identifier used by the database for the selected snapshot.
    """

    return fetch_snapshot_id(year, measurement)


@_make_tool
def list_asset_classes_tool(snapshot_id: int) -> List[str]:  # noqa: D401
    """List all asset-class labels present in the specified snapshot.

    Args:
        snapshot_id: Identifier obtained from :pyfunc:`fetch_snapshot_id_tool`.

    Returns:
        A list of asset-class strings such as ``["AFS", "Trading", "HTM"]``.
    """

    return list_asset_classes(snapshot_id)


@_make_tool
def fetch_component_amount_tool(snapshot_id: int, asset_class: str) -> float:  # noqa: D401
    """Return the dollar amount (**millions** USD) for an asset-class component.

    Args:
        snapshot_id: Portfolio snapshot identifier.
        asset_class: Asset-class label (case-insensitive).

    Returns:
        The component amount expressed in *millions* of U.S. dollars.
    """

    return fetch_component_amount(snapshot_id, asset_class)


@_make_tool
def convert_unit_tool(amount: float, from_unit: str, to_unit: str) -> float:  # noqa: D401
    """Convert a numeric *amount* between measurement units.

    Args:
        amount: The numeric value to convert.
        from_unit: The current unit of *amount* (e.g. ``"millions"``).
        to_unit: The desired unit (e.g. ``"billions"``).

    Returns:
        *amount* expressed in the **to_unit**.

    Example:
        >>> convert_unit_tool(347_562, "millions", "billions")
        347.562
    """

    return convert_unit(amount, from_unit=from_unit, to_unit=to_unit)

###############################################################################
# Supplementary / distraction wrapper – not needed for the optimal solution
###############################################################################


@_make_tool
def fetch_currency_rate_tool(date_iso: str, currency: str = "EUR") -> float:  # noqa: D401
    """Return the USD exchange rate for *currency* on a given date.

    Args:
        date_iso: Calendar date in ISO-8601 format (``YYYY-MM-DD``).
        currency: ISO currency code, default ``"EUR"``.

    Returns:
        The USD exchange rate as a float.
    """

    return fetch_currency_rate(date_iso, currency)


###############################################################################
# Aggregate all wrapped callables so that agent_runner.py can import them.
###############################################################################

TOOLS = [
    fetch_snapshot_id_tool,
    list_asset_classes_tool,
    fetch_component_amount_tool,
    convert_unit_tool,
    fetch_currency_rate_tool,
]
