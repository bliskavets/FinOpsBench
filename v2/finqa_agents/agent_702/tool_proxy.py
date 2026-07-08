from __future__ import annotations

"""tool_proxy.py – exposes the augmented finance helpers as *smolagents* tools.

This module is imported by `agent_runner.py`.  It wraps the primitive helper
functions defined in *tools_augmented.py* with the `@tool` decorator provided
by HuggingFace's *smolagents* package and publishes them in the ``TOOLS``
variable that `agent_runner.py` expects.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool  # type: ignore

# ---------------------------------------------------------------------------
# Low-level helper functions coming from the synthetic environment
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_financial_categories,
    get_category_code_by_description,
    get_fx_impact,
    compute_difference,
    get_average_fx_rate,
    convert_local_to_usd,
)

# ---------------------------------------------------------------------------
# Wrapper functions exposed to the agent (decorated with @tool)
# ---------------------------------------------------------------------------

@_make_tool
def list_available_financial_categories_tool() -> List[str]:  # noqa: D401
    """Return every human-readable financial category present in the DB.

    Example result: ["Revenue", "Net earnings", ...]

    Args:
        None
    Returns:
        List[str]: Sorted list of category descriptions.
    """
    return list_available_financial_categories()


@_make_tool
def get_category_code_by_description_tool(description: str) -> str:  # noqa: D401
    """Translate a human description such as "Revenue" to its canonical code.

    Args:
        description: Category description (case-insensitive).

    Returns:
        str: Corresponding category code (e.g. "REV").
    """
    return get_category_code_by_description(description)


@_make_tool
def get_fx_impact_tool(
    year: int,
    category_code: str,
    direction: str | None = "unfavourable",
) -> int:
    """Fetch the FX impact (USD millions) for the given filters.

    Args:
        year: Fiscal year (e.g. ``2015``).
        category_code: Canonical category code such as ``"REV"``.
        direction: Either ``"favourable"`` or ``"unfavourable"``.  Defaults
            to ``"unfavourable"`` when omitted or *None*.

    Returns:
        int: Impact expressed in USD millions.
    """
    _direction = direction or "unfavourable"
    return get_fx_impact(year, category_code, _direction)


@_make_tool
def compute_difference_tool(value_a: int, value_b: int) -> int:  # noqa: D401
    """Compute the arithmetic difference ``value_a - value_b``.

    Args:
        value_a: Minuend – the value from which *value_b* will be subtracted.
        value_b: Subtrahend – the value to subtract from *value_a*.

    Returns:
        int: The result of the subtraction ``value_a - value_b``.
    """
    return compute_difference(value_a, value_b)


# ---------------------------  Decoy utilities  -----------------------------

@_make_tool
def get_average_fx_rate_tool(as_of_date: str, currency: str) -> Optional[float]:
    """Return the stored FX rate (units of *currency* per 1 USD) for a date.

    Args:
        as_of_date: Date in ISO format (``YYYY-MM-DD``).
        currency: ISO currency code (e.g. ``"EUR"``).

    Returns:
        float | None: The FX rate or *None* if unavailable.
    """
    return get_average_fx_rate(as_of_date, currency)


@_make_tool
def convert_local_to_usd_tool(
    amount_local: float,
    as_of_date: str,
    currency: str,
) -> Optional[float]:
    """Convert a local-currency amount to USD using the stored FX rate.

    Args:
        amount_local: Nominal amount denominated in the local currency.
        as_of_date: Date of the rate (``YYYY-MM-DD``).
        currency: ISO currency code corresponding to the local amount.

    Returns:
        float | None: Equivalent USD amount, or ``None`` when the FX rate is
        missing.
    """
    return convert_local_to_usd(amount_local, as_of_date, currency)

# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_financial_categories_tool,
    get_category_code_by_description_tool,
    get_fx_impact_tool,
    compute_difference_tool,
    get_average_fx_rate_tool,   # decoy
    convert_local_to_usd_tool,  # decoy
]
