from __future__ import annotations

"""tool_proxy.py – bridge between *tools_augmented.py* and HuggingFace **smolagents**.

This file exposes the DB-access helpers from *tools_augmented.py* as
smolagents-compatible tools.  The exported list ``TOOLS`` is imported by
``agent_runner.py`` to build the agent.
"""

from typing import Any, Dict, List, Tuple

# ---------------------------------------------------------------------------
# Import the *domain* functions that actually talk to the SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_change_sources_by_event,
    get_latest_projected_impact_range,
    get_tax_benefit_balance,
    total_hardware_purchases,  # decoy – not needed for the optimal solution
    get_vendor_contact,        # decoy – not needed for the optimal solution
)

# ---------------------------------------------------------------------------
# Try to import the decorator that registers a function as a smolagents tool.
# When running in unit-test environments that lack the package we silently
# fall back to a *no-op* decorator so that ``import tool_proxy`` still works.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover

    def _make_tool(func):  # type: ignore
        """Fallback that returns its argument unchanged when *smolagents* absent."""
        return func

# ---------------------------------------------------------------------------
# Wrapped tools – doc-strings use Google-style so that smolagents can build
# JSON schemas automatically.
# ---------------------------------------------------------------------------


@_make_tool
def list_change_sources_by_event_tool(event_type: str) -> List[Dict[str, Any]]:
    """List all change sources of a specific event type.

    Args:
        event_type: Category such as "IRS", "Audit", "AccountingPolicy".

    Returns:
        A list where each item is ``{"id": int, "description": str}``.
    """

    return list_change_sources_by_event(event_type)


@_make_tool
def get_latest_projected_impact_range_tool(source_id: int) -> Tuple[int, int]:
    """Return the most recent projected reduction range for a change source.

    Args:
        source_id: Primary-key integer from ``change_sources.id``.

    Returns:
        Tuple ``(low, high)`` – both integers, whole USD.
    """

    return get_latest_projected_impact_range(source_id)


@_make_tool
def get_tax_benefit_balance_tool(as_of_date: str) -> int:
    """Fetch the unrecognized-tax-benefit balance recorded on a given date.

    Args:
        as_of_date: ISO date string (YYYY-MM-DD), e.g. "2011-06-30".

    Returns:
        Balance in whole USD.
    """

    return get_tax_benefit_balance(as_of_date)


# ---------------------------------------------------------------------------
# The next two are *decoy* tools – they are irrelevant for the best solution
# but included to preserve parity with the public API.
# ---------------------------------------------------------------------------


@_make_tool
def total_hardware_purchases_tool(year: int) -> float:
    """Return the total amount spent on hardware purchases in a calendar year.

    Args:
        year: Four-digit calendar year (e.g., 2011).

    Returns:
        Spend in USD (float).
    """

    return total_hardware_purchases(year)


@_make_tool
def get_vendor_contact_tool(name_substring: str) -> List[Dict[str, Any]]:
    """Look up vendor contacts whose *name* contains the given substring.

    Args:
        name_substring: Case-insensitive substring used to filter vendor names.

    Returns:
        List of dicts with keys ``name``, ``email``, ``phone``, ``is_preferred``.
    """

    return get_vendor_contact(name_substring)


# ---------------------------------------------------------------------------
# Public list imported by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_change_sources_by_event_tool,
    get_latest_projected_impact_range_tool,
    get_tax_benefit_balance_tool,
    total_hardware_purchases_tool,  # decoy
    get_vendor_contact_tool,        # decoy
]
