from __future__ import annotations

"""Proxy module that exposes the *augmented* finance-domain helpers as
*smolagents* compatible tools.

The :pymod:`agent_runner` script loads the symbol ``TOOLS`` from this module,
therefore we simply wrap every function from :pymod:`tools_augmented` with
smolagents' ``@tool`` decorator and assemble them into that list.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain helpers – imported from the synthetic-finance toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_entity,
    list_all_entities,
    get_fiscal_dates_for_range,
    fetch_cumulative_return,
    compute_difference,
    get_random_daily_close,
)

###############################################################################
# Tool wrappers – every wrapper MUST include a full Google-style docstring so  #
# that *smolagents* can derive a JSON schema automatically.                    #
###############################################################################


@_make_tool
def resolve_entity_tool(name: str) -> int:  # noqa: D401
    """Return the *internal* identifier that corresponds to an entity name.

    Args:
        name: Human-readable disclosure name (case-insensitive), e.g.
            ``"netapp inc ."`` or ``"S&P 500 information technology"``.

    Returns:
        Integer ``entity_id`` that uniquely identifies the given entity.
    """

    return resolve_entity(name)


@_make_tool
def list_all_entities_tool(prefix: str = "") -> List[str]:  # noqa: D401
    """List every entity stored in the synthetic finance database.

    Args:
        prefix: Optional case-insensitive prefix.  When provided, only entity
            names that *start* with this prefix will be returned.  Defaults to
            an empty string (no filtering).

    Returns:
        Alphabetically sorted list of entity names.
    """

    return list_all_entities(prefix)


@_make_tool
def get_fiscal_dates_for_range_tool(start: str, end: str) -> List[str]:  # noqa: D401
    """Return fiscal-period labels that fall between *start* and *end* (inclusive).

    Args:
        start: Lower-bound fiscal-period label (e.g. ``"4/09"``).
        end:   Upper-bound fiscal-period label (e.g. ``"4/14"``).

    Returns:
        List of fiscal-period labels ordered lexically (chronologically for the
        generated dataset).
    """

    return get_fiscal_dates_for_range(start, end)


@_make_tool
def fetch_cumulative_return_tool(entity_id: int, date_label: str) -> float:  # noqa: D401
    """Fetch the cumulative total return for a given entity and fiscal period.

    Args:
        entity_id: Identifier obtained via :pyfunc:`resolve_entity`.
        date_label: Fiscal-period label, e.g. ``"4/14"``.

    Returns:
        Cumulative total return value expressed on a $100 base (e.g. ``197.58``
        means +97.58 % relative to baseline).
    """

    return fetch_cumulative_return(entity_id, date_label)


@_make_tool
def compute_difference_tool(a: float, b: float, decimals: int = 2) -> float:  # noqa: D401
    """Compute *a − b* and round the result.

    Args:
        a: Minuend.
        b: Subtrahend.
        decimals: Number of decimal places to round to.  Defaults to ``2``.

    Returns:
        Rounded difference *a − b*.
    """

    return compute_difference(a, b, decimals=decimals)


@_make_tool
def get_random_daily_close_tool(entity_name: str) -> float:  # noqa: D401
    """Return a random historical closing price (distractor tool).

    Args:
        entity_name: Human-readable entity name.

    Returns:
        Random closing-price value pulled from the *daily_prices* table.  This
        tool is *not* required to solve the core task – it merely adds noise.
    """

    return get_random_daily_close(entity_name)


# ---------------------------------------------------------------------------
# Public tool list expected by `agent_runner.py`
# ---------------------------------------------------------------------------
TOOLS = [
    resolve_entity_tool,
    list_all_entities_tool,
    get_fiscal_dates_for_range_tool,
    fetch_cumulative_return_tool,
    compute_difference_tool,
    get_random_daily_close_tool,  # red herring
]
