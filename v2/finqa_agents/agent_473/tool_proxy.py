from __future__ import annotations

"""tool_proxy.py

This module exposes *smolagents*-compatible wrappers around the helper
functions defined in ``tools_augmented.py``.  The wrappers are registered via
``@_make_tool`` so that a ``ToolCallingAgent`` can discover and invoke them
at run-time.

The public symbol that the runner cares about is ``TOOLS`` – a list containing
all wrapped tool callables.
"""

from typing import Any, Dict, List

# ---------------------------------------------------------------------------
# Import the **business-logic** helpers (the real work happens here)
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_corporate_actions,
    get_share_change_by_action,
    get_financial_report,
    list_action_types,
    get_total_share_change_for_year,
)

# ---------------------------------------------------------------------------
# Import the decorator used by *smolagents* to mark tool functions.  If the
# library is absent (e.g., in an offline test environment) we fall back to a
# no-op decorator so that the module can still be imported safely.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – graceful degradation when library absent

    def _make_tool(func):  # type: ignore
        """Fallback that simply returns the original function unchanged."""

        return func


# ---------------------------------------------------------------------------
# Wrappers – the agent will call these, they in turn call the real helpers
# ---------------------------------------------------------------------------


@_make_tool
def search_corporate_actions_tool(keyword: str) -> List[Dict[str, Any]]:  # noqa: D401
    """Search corporate actions whose *description* contains the given keyword.

    Args:
        keyword: Case-insensitive substring to look for in the description.

    Returns:
        List of dicts with keys: ``id``, ``action_date``, ``description`` –
        sorted by ``action_date`` ascending.
    """

    return search_corporate_actions(keyword)


@_make_tool
def get_share_change_by_action_tool(action_id: int) -> int:  # noqa: D401
    """Return the net change in shares outstanding for a single action.

    Args:
        action_id: Primary key obtained from ``search_corporate_actions``.

    Returns:
        Signed integer – positive for issuances, negative for repurchases.
    """

    return get_share_change_by_action(action_id)


@_make_tool
def get_financial_report_tool(year: int, quarter: int = 4) -> Dict[str, Any]:  # noqa: D401
    """Fetch a quarterly financial report (defaults to year-end Q4).

    Args:
        year: Four-digit calendar year, e.g. ``2002``.
        quarter: Quarter number (1-4).  Default is **4**.

    Returns:
        Dict with keys: ``report_date``, ``year``, ``quarter``,
        ``outstanding_shares``.
    """

    return get_financial_report(year, quarter)


# --------------------------- supplementary / distractor --------------------


@_make_tool
def list_action_types_tool() -> List[str]:  # noqa: D401
    """List all distinct corporate action *type* names present in the DB."""

    return list_action_types()


@_make_tool
def get_total_share_change_for_year_tool(year: int) -> int:  # noqa: D401
    """Aggregate change in shares outstanding across *all* actions in a year.

    Args:
        year: Calendar year whose actions will be summed.

    Returns:
        Net change in shares outstanding (signed integer).
    """

    return get_total_share_change_for_year(year)


# ---------------------------------------------------------------------------
# Registry consumed by ``agent_runner.py``
# ---------------------------------------------------------------------------

TOOLS = [
    search_corporate_actions_tool,
    get_share_change_by_action_tool,
    get_financial_report_tool,
    list_action_types_tool,               # optional helper
    get_total_share_change_for_year_tool, # optional helper
]
