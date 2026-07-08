from __future__ import annotations

"""tool_proxy.py – exposes the exact same tool wrappers that the agent uses
so that *agent_runner.py* can import a ready-made ``TOOLS`` list.

Each public wrapper is decorated with ``@_make_tool`` from *smolagents* so that
smolagents can auto-generate JSON schemas and call them at runtime.  The
wrappers delegate all heavy lifting to the low-level helpers defined in
*tools_augmented.py*.

Because every wrapper must have a *Google-style* docstring with **Args** and
**Returns** sections for *each* parameter, we explicitly document every input
so that the JSON-schema generation performed by smolagents succeeds.
"""

from pathlib import Path  # noqa: F401 – retained for possible future use
import os
from typing import List

# ---------------------------------------------------------------------------
# Import the underlying business-logic functions                             #
# ---------------------------------------------------------------------------
from tools_augmented import (
    DB_PATH as _DB_PATH,
    fetch_previous_year,
    fetch_aro_ending_balance,
    compute_difference,
    compute_percent_of_base,
    format_percentage,
    fetch_liabilities_incurred,
    compute_liabilities_growth,
)

# ---------------------------------------------------------------------------
# Try to import the actual decorator; fall back to a no-op if unavailable    #
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – allow offline execution

    def _make_tool(func):  # type: ignore  # noqa: D401 – simple passthrough
        """Fallback replacement when *smolagents* cannot be imported."""

        return func

# ---------------------------------------------------------------------------
# Ensure the SQLite DB exists before any read-only query gets executed        #
# ---------------------------------------------------------------------------

def _ensure_db() -> None:
    """Create the augmented SQLite DB unless it already exists and is non-empty."""

    if (not os.path.exists(_DB_PATH)) or os.path.getsize(_DB_PATH) == 0:
        from synthetic_db_generator_augmented import main as _build_db

        _build_db(_DB_PATH)


# Perform the check at *import time* so that subsequent tool calls are safe.
_ensure_db()

# ---------------------------------------------------------------------------
# Tool wrappers – PUBLIC API                                                 #
# ---------------------------------------------------------------------------


@_make_tool
def fetch_previous_year_tool(year: int) -> int:  # noqa: D401
    """Return the fiscal year that immediately precedes *year*.

    Args:
        year: A four-digit fiscal year (e.g., ``2007``).

    Returns:
        The prior fiscal year (e.g., ``2006``).
    """

    return fetch_previous_year(year)


@_make_tool
def fetch_aro_ending_balance_tool(year: int) -> float:  # noqa: D401
    """Return the Asset-Retirement-Obligation ending balance for *year*.

    Args:
        year: Fiscal year whose ARO ending balance is requested.

    Returns:
        Ending ARO balance expressed in millions of US dollars.
    """

    return fetch_aro_ending_balance(year)


@_make_tool
def compute_difference_tool(new_value: float, old_value: float) -> float:  # noqa: D401
    """Compute an absolute difference.

    Args:
        new_value: The later-period numeric value.
        old_value: The earlier-period numeric value serving as the baseline.

    Returns:
        ``new_value − old_value`` (can be negative).
    """

    return compute_difference(new_value, old_value)


@_make_tool
def compute_percent_of_base_tool(delta: float, base: float) -> float:  # noqa: D401
    """Convert an absolute change into a percentage of *base*.

    Args:
        delta: Absolute change between two values.
        base:  Baseline value that ``delta`` is compared against.

    Returns:
        Percentage representation of the change (``delta / base × 100``).
    """

    return compute_percent_of_base(delta, base)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:  # noqa: D401
    """Render a numeric value as a percentage string.

    Args:
        value:    Raw percentage value (e.g., ``8.567``).
        decimals: Number of decimal places to retain; defaults to ``1``.

    Returns:
        A human-readable string like ``"8.6%"``.
    """

    return format_percentage(value, decimals)


# ----------------------------  Decoy / distraction tools  ----------------------------

@_make_tool
def fetch_liabilities_incurred_tool(year: int) -> float:  # noqa: D401
    """Decoy – retrieve liabilities-incurred figure for *year*.

    Args:
        year: Fiscal year of interest.

    Returns:
        Liabilities incurred (millions of USD) for that year.
    """

    return fetch_liabilities_incurred(year)


@_make_tool
def compute_liabilities_growth_tool(year: int) -> float:  # noqa: D401
    """Decoy – compute year-over-year growth in liabilities-incurred for *year*.

    Args:
        year: Fiscal year for which to calculate growth versus the prior year.

    Returns:
        Percentage growth (positive or negative) expressed as a float.
    """

    return compute_liabilities_growth(year)


# ---------------------------------------------------------------------------
# Public export consumed by *agent_runner.py*                                #
# ---------------------------------------------------------------------------

TOOLS: List = [
    fetch_previous_year_tool,
    fetch_aro_ending_balance_tool,
    compute_difference_tool,
    compute_percent_of_base_tool,
    format_percentage_tool,
    # decoys
    fetch_liabilities_incurred_tool,
    compute_liabilities_growth_tool,
]

__all__ = ["TOOLS"]