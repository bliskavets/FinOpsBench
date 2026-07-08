from __future__ import annotations

"""tool_proxy.py – Bridges the *augmented* finance tools with HuggingFace
smolagents so that they can be discovered & invoked by the LLM-driven agent
used in `agent_runner.py`.

The module exposes a list named `TOOLS` containing *wrapped* callables.  Each
wrapper is decorated with `@_make_tool`, which lets *smolagents* introspect
parameter types / doc-strings and automatically generate the correct JSON
schema for tool calls.
"""

from typing import Any, Dict, List

# ---------------------------------------------------------------------------
# Domain-specific business logic implemented elsewhere
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_allowance_type,
    get_allowance_amount_by_type_id,
    calculate_percentage,
    list_reporting_currencies,
    get_allowance_fx_amount,
)

# ---------------------------------------------------------------------------
# Import the decorator that registers a function as a smolagents tool.  We add
# a minimal fallback so this file still imports cleanly in environments where
# *smolagents* is unavailable (e.g., during static analysis).
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – should not happen in eval env

    def _make_tool(fn):  # type: ignore[misc]
        """No-op shim used only when *smolagents* is missing."""

        return fn


# ---------------------------------------------------------------------------
# 🎯  Primary tools – required for the optimal reasoning path
# ---------------------------------------------------------------------------


@_make_tool
def find_allowance_type_tool(search_term: str) -> Dict[str, Any]:
    """Locate an allowance category whose *short code* or *full name* matches
    the provided text fragment (case-insensitive).

    Args:
        search_term: Text such as "borrowed" or "allowance for other funds".

    Returns:
        A dictionary with keys:
            • ``type_id`` – internal numeric identifier.
            • ``short_code`` – canonical short label (e.g., "borrowed").
            • ``full_name``  – descriptive name of the allowance category.
    """

    return find_allowance_type(search_term)


@_make_tool
def get_allowance_amount_by_type_id_tool(year: int, type_id: int) -> float:
    """Return the allowance amount (USD millions) for the given *year* and
    *type_id*.

    Args:
        year: Fiscal year (e.g., 2018).
        type_id: Identifier obtained from ``find_allowance_type_tool``.

    Returns:
        Dollar amount recorded in the *allowances* table.
    """

    return get_allowance_amount_by_type_id(year, type_id)


@_make_tool
def calculate_percentage_tool(
    numerator: float, *, denominator: float, decimals: int = 1
) -> str:
    """Compute *numerator* as a percentage of *denominator*.

    Args:
        numerator: Value forming the top of the fraction.
        denominator: Value forming the bottom of the fraction.
        decimals: Number of decimal places to include (default: 1).

    Returns:
        Percentage string like "54.2%".
    """

    return calculate_percentage(numerator, denominator, decimals)


# ---------------------------------------------------------------------------
# 🪀  Supplementary / distraction tools – not needed for the minimal plan
# ---------------------------------------------------------------------------


@_make_tool
def list_reporting_currencies_tool() -> List[str]:
    """Return ISO currency codes present in the *reporting_currencies* table."""

    return list_reporting_currencies()


@_make_tool
def get_allowance_fx_amount_tool(year: int, search_term: str, currency: str) -> float:
    """Fetch an allowance amount expressed in a specific *currency*.

    Args:
        year: Fiscal year (e.g., 2018).
        search_term: Text fragment identifying the allowance category.
        currency: ISO currency code such as "USD" or "CAD".

    Returns:
        Allowance amount denominated in the requested currency.
    """

    return get_allowance_fx_amount(year, search_term, currency)


# ---------------------------------------------------------------------------
# 📦  Aggregate all callable tool objects in the order we wish to expose them.
# ---------------------------------------------------------------------------
TOOLS = [
    find_allowance_type_tool,
    get_allowance_amount_by_type_id_tool,
    calculate_percentage_tool,
    # The following are auxiliary / distractor tools
    list_reporting_currencies_tool,
    get_allowance_fx_amount_tool,
]
