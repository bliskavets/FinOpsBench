from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
This module exposes the **exact** list of callable tools that the evaluation
harness (via *agent_runner.py*) imports as ``TOOLS``.  Every function here is a
thin, fully-documented wrapper around the real implementation that lives in
``tools_augmented.py``.

The wrappers are required because the *smolagents* ``@tool`` decorator inspects
the function signature **and** the Google-style docstring in order to build a
JSON schema that LLMs can consume during tool calling.  Therefore each wrapper
includes an "Args:" section that documents every parameter.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
#  Domain-specific implementations imported from the augmented tool library
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_entity_id,
    list_debt_instruments,
    get_instrument_maturity,
    calculate_percent_change,
    format_percentage,
    get_average_interest_rate,  # distraction
)

# ---------------------------------------------------------------------------
#                        Thin decorator wrappers
# ---------------------------------------------------------------------------


@_make_tool
def get_entity_id_tool(entity_name: str) -> int:
    """Return the numeric identifier for a reporting entity.

    Args:
        entity_name: Exact name of the entity as stored in the database
            (e.g., "Citigroup Parent Company").

    Returns:
        The primary-key *id* corresponding to *entity_name*.
    """
    return get_entity_id(entity_name)


@_make_tool
def list_debt_instruments_tool(
    entity_id: int,
    instrument_type: Optional[str] = None,
) -> List[Tuple[int, str]]:  # type: ignore[type-arg]
    """List the debt instruments issued by a specific entity.

    Args:
        entity_id: Numeric identifier of the entity whose instruments are
            requested.
        instrument_type: Optional filter such as "Fixed" or "Floating". If
            *None*, no filtering is applied and every instrument is returned.

    Returns:
        A list of tuples ``(instrument_id, instrument_name)``.
    """
    return list_debt_instruments(entity_id, instrument_type)


@_make_tool
def get_instrument_maturity_tool(instrument_id: int, year: int) -> int:
    """Retrieve the maturity amount for a single instrument in a given year.

    Args:
        instrument_id: Primary-key identifier of the debt instrument.
        year: Calendar year for which the maturity amount is requested.

    Returns:
        Maturity amount expressed in *millions* of U.S. dollars.
    """
    return get_instrument_maturity(instrument_id, year)


@_make_tool
def calculate_percent_change_tool(old_value: float, new_value: float, decimals: int = 1) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value: Base-period numeric value.
        new_value: Comparison-period numeric value.
        decimals: Number of decimal places to round the result to. Defaults to
            1.

    Returns:
        Percentage change rounded to *decimals* decimal places.
    """
    return calculate_percent_change(old_value, new_value, decimals)


@_make_tool
def format_percentage_tool(value: float) -> str:
    """Format a numeric value as a percentage string with one decimal place.

    Args:
        value: Numeric value representing a percent (e.g., 13.3).

    Returns:
        String formatted as "{value:.1f}%" (e.g., "13.3%").
    """
    return format_percentage(value)


@_make_tool
def get_average_interest_rate_tool(entity_name: str) -> float:
    """Return a mocked-up average interest rate for the given entity.

    This is intentionally a *distraction* tool – it is **not** required to
    solve the evaluation task but is provided to increase the search space of
    possible actions.

    Args:
        entity_name: Name of the reporting entity.

    Returns:
        Pseudo-random interest rate associated with the entity.
    """
    return get_average_interest_rate(entity_name)


# ---------------------------------------------------------------------------
#  The list imported by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    get_entity_id_tool,
    list_debt_instruments_tool,
    get_instrument_maturity_tool,
    calculate_percent_change_tool,
    format_percentage_tool,
    get_average_interest_rate_tool,  # distraction
]