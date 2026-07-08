from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Public, *smolagents*-compatible wrapper around the helper functions that live
in ``tools_augmented.py``.  The only purpose of this file is to expose an
array called ``TOOLS`` containing JSON-schema ready *tool* callables so that
`agent_runner.py` can import and pass them to a `ToolCallingAgent`.

Each helper from the augmented toolbox is re-exported via a thin wrapper that
adds the `@tool` decorator from *smolagents*.  These wrappers do ZERO extra
work – they merely forward the call – but the decorator is required so that
smolagents can automatically derive the argument/return schema for the LLM.
"""

from typing import List, Tuple

# ---------------------------------------------------------------------------
# 1️⃣  Dependency-light import of the decorator.  If *smolagents* is not
#     available we fall back to a no-op decorator so that static type-checking
#     and offline unit-tests can still import this module.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – CI may run without smolagents

    def _make_tool(fn):  # type: ignore
        """Fallback that returns the function unchanged when smolagents is absent."""

        return fn

# ---------------------------------------------------------------------------
# 2️⃣  Import the underlying business-logic helpers.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_rate_types,
    get_rate_type_description,
    list_years_for_rate_type,
    get_effective_rate,
    list_component_names,
    get_component_rate,
    compute_effective_rate_from_components,
    get_average_effective_rate,
    get_max_effective_rate,
)

# ---------------------------------------------------------------------------
# 3️⃣  Wrapper definitions – one per helper.
# ---------------------------------------------------------------------------


@_make_tool
def list_available_rate_types_tool() -> List[str]:
    """Return every rate-type code stored in the finance database.

    Returns:
        A list of machine-readable codes such as
        ``["effective_income_tax_cont_ops", ...]``.
    """

    return list_available_rate_types()


@_make_tool
def get_rate_type_description_tool(rate_type_code: str) -> str:
    """Return a human-readable description for *rate_type_code*.

    Args:
        rate_type_code: The symbolic code identifying a tax-rate type.

    Returns:
        A verbose sentence describing the rate type.
    """

    return get_rate_type_description(rate_type_code)


@_make_tool
def list_years_for_rate_type_tool(rate_type_code: str) -> List[int]:
    """Return all calendar years that contain data for the supplied code.

    Args:
        rate_type_code: Rate-type code of interest.

    Returns:
        A list of integer years, ascending.
    """

    return list_years_for_rate_type(rate_type_code)


@_make_tool
def get_effective_rate_tool(rate_type_code: str, year: int) -> float:
    """Return the effective tax-rate percentage for *year*.

    Args:
        rate_type_code: Rate-type code whose value is requested.
        year: Calendar year (e.g. ``2006``).

    Returns:
        The tax-rate value as a float (e.g. ``44.8`` for 44.8 %).
    """

    return get_effective_rate(rate_type_code, year)


@_make_tool
def list_component_names_tool() -> List[str]:
    """Return all tax-rate component names present in the database."""

    return list_component_names()


@_make_tool
def get_component_rate_tool(component_name: str, year: int) -> float:
    """Return a single component percentage for *component_name* in *year*.

    Args:
        component_name: Name of the component (e.g. ``"statutory_us_income_tax_rate"``).
        year: Calendar year.

    Returns:
        The component’s percentage value as a float.
    """

    return get_component_rate(component_name, year)


@_make_tool
def compute_effective_rate_from_components_tool(year: int) -> float:
    """Sum all component rates for *year* and return the rounded total.

    Args:
        year: Calendar year to compute.

    Returns:
        The rounded sum of all component rates (one decimal place).
    """

    return compute_effective_rate_from_components(year)


@_make_tool
def get_average_effective_rate_tool(start_year: int, end_year: int, rate_type_code: str) -> float:
    """Return the mean effective rate between *start_year* and *end_year*.

    Args:
        start_year: First year of the interval (inclusive).
        end_year: Last year of the interval (inclusive).
        rate_type_code: Rate-type code to average.

    Returns:
        The average effective rate rounded to two decimals.
    """

    return get_average_effective_rate(start_year, end_year, rate_type_code)


@_make_tool
def get_max_effective_rate_tool(rate_type_code: str) -> Tuple[int, float]:
    """Return the (year, value) where the effective rate peaks for the code.

    Args:
        rate_type_code: Rate-type code to inspect.

    Returns:
        A tuple ``(year, value)``.
    """

    return get_max_effective_rate(rate_type_code)

# ---------------------------------------------------------------------------
# 4️⃣  Public export consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_rate_types_tool,
    get_rate_type_description_tool,
    list_years_for_rate_type_tool,
    get_effective_rate_tool,
    list_component_names_tool,
    get_component_rate_tool,
    compute_effective_rate_from_components_tool,
    get_average_effective_rate_tool,
    get_max_effective_rate_tool,
]
