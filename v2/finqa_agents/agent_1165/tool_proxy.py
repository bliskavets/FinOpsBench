from __future__ import annotations

"""tool_proxy.py – exposes the exact same callable tools that exist in
tools_augmented.py but wrapped for use with HuggingFace **smolagents**.

Each wrapper is decorated with ``@_make_tool`` so that *smolagents* can
extract argument/return-type schemas automatically.  The list of wrappers is
exported as the ``TOOLS`` variable which is imported by *agent_runner.py*.
"""

from typing import List, Optional

from tools_augmented import (
    list_available_indicators,
    get_indicator_id,
    get_indicator_value,
    compute_percentage_change,
)

# ---------------------------------------------------------------------------
# smolagents' decorator – fall back to a no-op if the package is unavailable
# (makes this file importable even in environments without smolagents).
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ModuleNotFoundError:  # pragma: no cover – offline/CI safety net
    def _make_tool(func):  # type: ignore
        return func


# ---------------------------------------------------------------------------
# Tool wrappers
# ---------------------------------------------------------------------------

@_make_tool
def list_available_indicators_tool() -> List[str]:
    """Return the names of all financial indicators available in the database.

    Returns:
        A list of indicator names (e.g. ["RISK_FREE_RATE", "GDP_GROWTH", …]).
    """
    return list_available_indicators()


@_make_tool
def get_indicator_id_tool(indicator_name: str) -> Optional[int]:
    """Translate a textual indicator name to its internal numeric identifier.

    Args:
        indicator_name: Exact name of the indicator (e.g. "RISK_FREE_RATE").

    Returns:
        The numeric primary-key ID used internally in the database, or ``None``
        if no such indicator exists.
    """
    return get_indicator_id(indicator_name)


@_make_tool
def get_indicator_value_tool(year: int, indicator_id: int) -> Optional[float]:
    """Retrieve the stored value for a specific indicator in a given year.

    Args:
        year: Calendar year (e.g. ``2010``).
        indicator_id: Numeric ID as returned by ``get_indicator_id_tool``.

    Returns:
        The indicator value as a ``float`` or ``None`` if absent.
    """
    return get_indicator_value(year, indicator_id)


@_make_tool
def compute_percentage_change_tool(new_value: float, old_value: float) -> float:
    """Compute percentage change using the formula `(new − old) / old × 100`.

    Args:
        new_value: The more recent/current period value.
        old_value: The baseline/older period value (must not be zero).

    Returns:
        The percentage change expressed as a float (e.g. ``8.33``).
    """
    return compute_percentage_change(new_value, old_value)


# ---------------------------------------------------------------------------
# Public list imported by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_indicators_tool,
    get_indicator_id_tool,
    get_indicator_value_tool,
    compute_percentage_change_tool,
]
