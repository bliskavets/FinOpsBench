from __future__ import annotations

"""Tool proxy that exposes every helper in *tools_augmented.py* as a
smolagents-compatible callable.

The *agent_runner.py* script imports the ``TOOLS`` list from this module and
passes it to a ``ToolCallingAgent``.  Each entry in ``TOOLS`` is a thin wrapper
around a lower-level helper that actually touches the synthetic SQLite
backend or performs a small numerical transformation.

The wrappers do **not** add new behaviour – they only provide the JSON schema
(and thus the OpenAPI metadata) that *smolagents* needs at runtime.
"""

from typing import List, Optional

from tools_augmented import (
    list_all_assumption_types,
    get_type_id_by_name,
    list_years_with_value,
    get_assumption_value_for_year,
    get_risk_free_rate,
    compute_percent_change,
    # – distractors / supplementary helpers
    get_risk_free_rate_projection,
    get_expected_life,
)

from smolagents.tools import tool as _make_tool

################################################################################
# Core tools – required for the optimal solution path
################################################################################

@_make_tool
def list_all_assumption_types_tool() -> List[str]:
    """Return every assumption-type name registered in the catalogue.

    Returns:
        A list of human-readable assumption type strings, e.g.
        ``["risk_free_rate", "expected_life", ...]``.
    """

    return list_all_assumption_types()


@_make_tool
def get_type_id_by_name_tool(name: str) -> Optional[int]:
    """Resolve an assumption-type *name* to its internal numeric identifier.

    Args:
        name: Human-readable assumption type (e.g. ``"risk_free_rate"``).
    Returns:
        The corresponding primary-key integer or ``None`` if the name is
        unknown.
    """

    return get_type_id_by_name(name)


@_make_tool
def list_years_with_value_tool(type_id: int) -> List[int]:
    """List fiscal years that have a numeric value recorded for *type_id*.

    Args:
        type_id: Primary-key value from the ``assumption_types`` table.
    Returns:
        Sorted list of years, e.g. ``[2002, 2003, 2004]``.
    """

    return list_years_with_value(type_id)


@_make_tool
def get_assumption_value_for_year_tool(type_id: int, year: int) -> Optional[float]:
    """Retrieve the numeric value stored for *(type_id, year)*.

    Args:
        type_id: Internal id of the assumption type.
        year:    Fiscal year of interest.
    Returns:
        Numeric value (``float``) or ``None`` if absent.
    """

    return get_assumption_value_for_year(type_id, year)


@_make_tool
def get_risk_free_rate_tool(year: int) -> Optional[float]:
    """Convenience wrapper that directly returns the risk-free rate for *year*.

    Args:
        year: Fiscal year (e.g. 2004).
    Returns:
        Approximate risk-free rate expressed in percentage points or ``None``
        if the data is missing.
    """

    return get_risk_free_rate(year)


@_make_tool
def compute_percent_change_tool(old_value: float, new_value: float) -> float:
    """Compute percentage change using the formula ``(new − old) / old × 100``.

    Args:
        old_value: Baseline figure.
        new_value: Updated figure.
    Returns:
        Percentage change (positive ⇒ increase, negative ⇒ decrease).
    """

    return compute_percent_change(old_value, new_value)

################################################################################
# Supplementary / distraction tools – not needed for the optimal plan but
# included to mirror the full tool set available inside *tools_augmented.py*.
################################################################################

@_make_tool
def get_risk_free_rate_projection_tool(year: int) -> Optional[float]:
    """Return *projected* future risk-free rate (noise function).

    Args:
        year: Future fiscal year.
    Returns:
        Projected risk-free rate or ``None`` if unavailable.
    """

    return get_risk_free_rate_projection(year)


@_make_tool
def get_expected_life_tool(year: int) -> Optional[float]:
    """Return expected option-contract life in years (decoy helper).

    Args:
        year: Fiscal year.
    Returns:
        Expected life in years or ``None`` if not recorded.
    """

    return get_expected_life(year)

################################################################################
# Public list consumed by *agent_runner.py*
################################################################################

TOOLS = [
    list_all_assumption_types_tool,
    get_type_id_by_name_tool,
    list_years_with_value_tool,
    get_assumption_value_for_year_tool,
    get_risk_free_rate_tool,
    compute_percent_change_tool,
    get_risk_free_rate_projection_tool,
    get_expected_life_tool,
]
