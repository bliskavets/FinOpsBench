from __future__ import annotations

"""Tool proxy that exposes the augmented finance-scenario helpers to
*smolagents* in the exact format expected by `agent_runner.py`.

The file merely wraps the low-level helpers living in *tools_augmented.py*
with the `@_make_tool` decorator so that the agent can invoke them through
LLM tool-calling messages.
"""

from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Import the **real** business-logic functions
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_cash_categories,
    get_category_code_by_description,
    get_restricted_cash_amount,
    get_total_restricted_cash,
    calculate_percentage,
    get_hedge_swap_overview,
)

# ---------------------------------------------------------------------------
# Robust import of the decorator – fall back to a lightweight stub if the
# *smolagents* package is unavailable (e.g. during certain offline tests).
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – evaluation infra will provide real pkg

    class _StubTool:  # minimal wrapper replicating the public interface
        """Replacement for *smolagents* Tool object when the library is absent."""

        def __init__(self, fn):
            self.fn = fn
            # The name that *smolagents* exposes to the LLM omits the "_tool" suffix
            self.__name__ = fn.__name__.replace("_tool", "")
            self.description = fn.__doc__ or ""

        def __call__(self, *args, **kwargs):
            return self.fn(*args, **kwargs)

    def _make_tool(fn):  # noqa: D401 – decorator preserving signature
        """Fallback decorator that returns the stub Tool wrapper."""

        return _StubTool(fn)

# ---------------------------------------------------------------------------
# Thin wrappers adding explicit type annotations (required by smolagents)
# ---------------------------------------------------------------------------


@_make_tool
def list_cash_categories_tool() -> List[Tuple[str, str]]:
    """Return all restricted-cash category codes with their descriptions.

    Returns:
        List of tuples ``(code, description)`` sorted alphabetically by code.
    """

    return list_cash_categories()


@_make_tool
def get_category_code_by_description_tool(keyword: str) -> Optional[str]:
    """Find the *code* of the first category whose description contains *keyword*.

    Args:
        keyword: Case-insensitive substring (e.g. "insurance trusts").

    Returns:
        Matching category code or ``None`` if no match is found.
    """

    return get_category_code_by_description(keyword)


@_make_tool
def get_restricted_cash_amount_tool(date_iso: str, category_code: str) -> int:
    """Get restricted-cash amount for *category_code* on *date_iso*.

    Args:
        date_iso: ISO date string, e.g. "2006-07-01".
        category_code: Canonical category code like "insurance_trusts".

    Returns:
        Dollar amount (integer).
    """

    return get_restricted_cash_amount(date_iso, category_code)


@_make_tool
def get_total_restricted_cash_tool(date_iso: str) -> int:
    """Return **total** restricted cash for the supplied date.

    Args:
        date_iso: ISO date string, e.g. "2006-07-01".

    Returns:
        Total restricted cash (integer dollars).
    """

    return get_total_restricted_cash(date_iso)


@_make_tool
def calculate_percentage_tool(part: int, whole: int, rounding: str = "round") -> str:
    """Convert numbers to a human-readable integer percentage string.

    Args:
        part: Numerator value.
        whole: Denominator value.
        rounding: One of ``"round"`` (default), ``"floor"`` or ``"ceil"``.

    Returns:
        Percentage string, e.g. "81%".
    """

    return calculate_percentage(part, whole, rounding)


@_make_tool
def get_hedge_swap_overview_tool(limit: int = 3) -> List[Tuple[int, str, int, float, str]]:
    """Return a random sample of hedge-swap agreements (distractor tool).

    Args:
        limit: Maximum number of rows to return.

    Returns:
        List of tuples ``(swap_id, start_date, notional, fair_value, status)``.
    """

    return get_hedge_swap_overview(limit)


# ---------------------------------------------------------------------------
# Public list imported by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_cash_categories_tool,
    get_category_code_by_description_tool,
    get_restricted_cash_amount_tool,
    get_total_restricted_cash_tool,
    calculate_percentage_tool,
    get_hedge_swap_overview_tool,
]
