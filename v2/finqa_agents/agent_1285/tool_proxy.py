from __future__ import annotations

"""tool_proxy.py – Glue layer that exposes the *real* domain functions in
`tools_augmented.py` as smolagents-compatible tool callables.

The *only* purpose of this file is to create thin wrappers around each domain
function, decorate them with `@_make_tool`, and export them via the TOOLS list
so that `agent_runner.py` can import and use them.
"""

from typing import List, Dict, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain functions to wrap
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_discovery_series_info,
    get_security_id,
    get_latest_observation_date,
    get_cumulative_total_return,
    calculate_percent_outperformance,
    get_daily_closing_price,
    list_corporate_actions,
)

###############################################################################
# Wrapper definitions – explicit type hints required by smolagents
###############################################################################


@_make_tool
def get_discovery_series_info_tool() -> List[Dict[str, str]]:
    """Return meta-data for every Discovery share-class series.

    Returns:
        List of dictionaries with keys ``letter`` and ``ticker``.
    """

    return get_discovery_series_info()


@_make_tool
def get_security_id_tool(ticker: str) -> int:
    """Translate a ticker (e.g. ``"disck"``) into the internal ``security_id``.

    Args:
        ticker: Security ticker symbol.
    Returns:
        Integer identifier used inside the database.
    """

    return get_security_id(ticker)


@_make_tool
def get_latest_observation_date_tool(metric: str = "cumulative_total_return") -> str:
    """Return the latest ISO date for which *metric* data exists.

    Args:
        metric: Metric name in the ``return_observation`` table.
    Returns:
        ISO-formatted date string (YYYY-MM-DD).
    """

    return get_latest_observation_date(metric)


@_make_tool
def get_cumulative_total_return_tool(security_id: int, as_of: str) -> float:
    """Fetch the cumulative total return for a security on a given date.

    Args:
        security_id: Internal security identifier.
        as_of: ISO date string.
    Returns:
        Cumulative total return value as a float.
    """

    return get_cumulative_total_return(security_id, as_of)


@_make_tool
def calculate_percent_outperformance_tool(subject_value: float, baseline_value: float) -> float:
    """Compute percentage out-performance of ``subject_value`` vs ``baseline_value``.

    Formula: (subject − baseline) / baseline * 100.

    Args:
        subject_value: Subject metric value.
        baseline_value: Baseline metric value.
    Returns:
        Raw percentage out-performance.
    """

    return calculate_percent_outperformance(subject_value, baseline_value)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not needed for the optimal solution
# ---------------------------------------------------------------------------


@_make_tool
def get_daily_closing_price_tool(security_id: int, date: str) -> float:
    """Return the daily closing price for a security (mostly a decoy).

    Args:
        security_id: Internal security ID.
        date: ISO date string.
    Returns:
        Closing price as float.
    """

    return get_daily_closing_price(security_id, date)


@_make_tool
def list_corporate_actions_tool(security_id: int) -> List[Tuple[str, str]]:
    """List corporate actions for the specified security (decoy).

    Args:
        security_id: Internal security ID.
    Returns:
        List of (action_date, action_type) tuples.
    """

    return list_corporate_actions(security_id)


# ---------------------------------------------------------------------------
# Public export that agent_runner.py expects
# ---------------------------------------------------------------------------

TOOLS = [
    get_discovery_series_info_tool,
    get_security_id_tool,
    get_latest_observation_date_tool,
    get_cumulative_total_return_tool,
    calculate_percent_outperformance_tool,
    # Extra tools – included for completeness / possible distraction
    get_daily_closing_price_tool,
    list_corporate_actions_tool,
]