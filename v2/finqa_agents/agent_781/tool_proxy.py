from __future__ import annotations

"""tool_proxy.py

This module wraps the helper functions defined in *tools_augmented.py* with
`@smolagents.tools.tool` so that they can be called by a *smolagents* agent
(see ``agent_runner.py``).

Every wrapper MUST have a complete, Google-style docstring with *Args*/*Returns*
sections because **smolagents** turns the docstrings into a JSON schema.  A
missing argument description will raise a ``DocstringParsingException`` – this
was the root-cause of the previous failure.  We therefore provide explicit
argument documentation for *every* tool.
"""

from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Import the underlying business-logic helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_cruise_line_profile,
    list_ship_names_for_cruise_line,
    get_ship_spec,
    list_route_regions_for_ship,
    get_ship_gross_tonnage,
)

# ---------------------------------------------------------------------------
# smolagents – fall back to a no-op decorator when the package is absent
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – allows execution without smolagents

    def _make_tool(fn):  # type: ignore
        """Return *fn* unchanged when *smolagents* is not installed.*"""

        return fn


# =========================
# Tool wrappers (with rich docstrings)
# =========================


@_make_tool
def get_cruise_line_profile_tool(line_name: str) -> Dict[str, Any]:
    """Return basic profile information for a cruise line.

    Args:
        line_name: Official name of the cruise line (e.g. ``"TUI Cruises"``).

    Returns:
        A dictionary with keys ``id``, ``headquarters`` and ``year_founded``.
        If the cruise line is not found an **empty dict** is returned.
    """

    return get_cruise_line_profile(line_name)


@_make_tool
def list_ship_names_for_cruise_line_tool(line_name: str) -> List[str]:
    """List the ships that belong to a given cruise line.

    Args:
        line_name: Official name of the cruise line whose fleet you want.

    Returns:
        An **alphabetically sorted** list with the names of the ships
        (empty list if the cruise line is unknown or has no registered ships).
    """

    return list_ship_names_for_cruise_line(line_name)


@_make_tool
def get_ship_spec_tool(ship_name: str, spec_key: str) -> Any:  # noqa: ANN401 – dynamic return
    """Retrieve a specific technical specification for a ship.

    Args:
        ship_name: Name of the vessel (e.g. ``"Mein Schiff 1"``).
        spec_key:  Specification key you want (e.g. ``"berth_capacity"``).

    Returns:
        The stored value. If the text in the database is purely numeric the
        value is returned as an ``int``; otherwise a ``str`` is returned.  If
        the ship or the spec does not exist, **None** is returned.
    """

    return get_ship_spec(ship_name, spec_key)


# ---------------------------------------------------------------------------
# Distraction / supplementary helpers – not required for the optimal answer
# ---------------------------------------------------------------------------


@_make_tool
def list_route_regions_for_ship_tool(ship_name: str) -> List[str]:
    """Return the distinct geographic regions a ship sails to.

    Args:
        ship_name: Name of the vessel whose itinerary you want to inspect.

    Returns:
        A list with the region names (may be empty).  This information is **not
        needed** for solving the berth-capacity question – it exists only to
        add noise to the toolset.
    """

    return list_route_regions_for_ship(ship_name)


@_make_tool
def get_ship_gross_tonnage_tool(ship_name: str) -> Optional[int]:
    """Return the gross tonnage of a ship.

    Args:
        ship_name: Name of the vessel.

    Returns:
        The gross tonnage as an ``int`` if the data is available; otherwise
        **None**.  This tool is a *decoy* and is likewise not required for the
        berth-capacity calculation.
    """

    return get_ship_gross_tonnage(ship_name)


# ---------------------------------------------------------------------------
# Public list of tools consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    get_cruise_line_profile_tool,
    list_ship_names_for_cruise_line_tool,
    get_ship_spec_tool,
    list_route_regions_for_ship_tool,
    get_ship_gross_tonnage_tool,
]
