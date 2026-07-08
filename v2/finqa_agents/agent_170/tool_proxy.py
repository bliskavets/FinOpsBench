from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the same high-level helpers that live in *tools_augmented.py* as
*smolagents* tools so that **agent_runner.py** can import them via the
``TOOLS`` list and let the LLM call them programmatically.

Every wrapper merely forwards to its underlying implementation while adding a
concise, fully-typed docstring – required by *smolagents* so that it can build
a JSON schema for the function call.
"""

from typing import List, Union

# ---------------------------------------------------------------------------
# Low-level business logic (already implemented elsewhere)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_country_code,
    list_pension_plans,
    get_obligation_amount,
    compute_difference,
    list_obligation_types,  # <- decoy helper; not needed for the optimal plan
)

# ---------------------------------------------------------------------------
# Try to import the decorator that turns plain callables into *smolagents* tools
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – still allow import in offline CI

    # Provide a no-op fallback so that importing this module never explodes even
    # if *smolagents* is absent (e.g. during static analysis).
    def _make_tool(fn=None, **_):  # type: ignore
        if fn is None:
            # decorator was invoked with parentheses: @_make_tool()
            return lambda real_fn: real_fn
        return fn

# ---------------------------------------------------------------------------
# Public wrappers – one for each helper we wish to expose to the agent
# ---------------------------------------------------------------------------


@_make_tool
def get_country_code_tool(country_name: str) -> str:
    """Return the two-letter ISO country code that corresponds to *country_name*.

    Args:
        country_name: Human-readable country, e.g. ``"Germany"``.

    Returns:
        The matching ISO code such as ``"DE"``.
    """
    return get_country_code(country_name)


@_make_tool
def list_pension_plans_tool(country_code: str) -> List[str]:
    """List every pension-plan registered for the supplied *country_code*.

    Args:
        country_code: Two-letter ISO country code (e.g. ``"DE"``).

    Returns:
        Ordered list of pension-plan names.
    """
    return list_pension_plans(country_code)


@_make_tool
def get_obligation_amount_tool(plan_name: str, obligation_code: str, year: int) -> int:
    """Retrieve the obligation amount (in USD millions).

    Args:
        plan_name: Name of the pension plan, e.g. ``"German Pension Plan"``.
        obligation_code: Code like ``"ABO"`` or ``"PBO"``.
        year: Fiscal year (e.g. 2015).

    Returns:
        Obligation amount expressed in **millions** of USD.
    """
    return get_obligation_amount(plan_name, obligation_code, year)


@_make_tool
def compute_difference_tool(amount_a: Union[int, float], amount_b: Union[int, float]) -> float:
    """Return the arithmetic difference ``amount_a − amount_b``.

    Args:
        amount_a: First value (minuend).
        amount_b: Second value (subtrahend).

    Returns:
        Signed difference (same units as the inputs).
    """
    return compute_difference(amount_a, amount_b)


# ---------------------------------------------------------------------------
# Decoy tool – not needed for the correct reasoning chain but provided for
# completeness / realism.
# ---------------------------------------------------------------------------

@_make_tool
def list_obligation_types_tool() -> List[str]:
    """Return every obligation *code* present in the DB (ABO, PBO, …).

    Returns:
        List of obligation codes.
    """
    return list_obligation_types()

# ---------------------------------------------------------------------------
# Registry consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    get_country_code_tool,
    list_pension_plans_tool,
    get_obligation_amount_tool,
    compute_difference_tool,
    list_obligation_types_tool,
]
