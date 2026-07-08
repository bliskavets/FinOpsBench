from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Glue-layer between the low-level helpers in ``tools_augmented.py`` and the
*smolagents* framework.  Each helper is wrapped with the ``@_make_tool``
decorator so that the agent runner can automatically derive a JSON schema from
its signature and docstring.

Only the wrapper callables are exported.  ``agent_runner.py`` simply imports
``TOOLS`` and passes the list to ``ToolCallingAgent``.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying domain-specific helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_effect_type_id,
    get_year_id,
    get_effect_value_by_ids,
    get_annual_effect_value,
    compute_absolute_change,
    compute_percentage_change,
    get_quarterly_average,
    list_available_effect_codes,
    get_macro_indicator,
)

###############################################################################
# Wrapper functions – **each** needs a full Google-style docstring so that    #
# *smolagents* can infer the argument schema.                                 #
###############################################################################


@_make_tool
def get_effect_type_id_tool(effect_code: str) -> int:  # noqa: D401
    """Return the internal numeric ID associated with an *effect_code*.

    Args:
        effect_code: The textual identifier that appears in the SEC table,
            e.g. ``"effects_foreign_ops_tax_credits"``.

    Returns:
        The surrogate primary-key (integer) stored in the *effect_types* table.
    """

    return get_effect_type_id(effect_code)


@_make_tool
def get_year_id_tool(calendar_year: int) -> int:  # noqa: D401
    """Translate a calendar year into its surrogate key used in the DB.

    Args:
        calendar_year: Four-digit year such as ``2006``.

    Returns:
        Integer primary-key from the *years* table.
    """

    return get_year_id(calendar_year)


@_make_tool
def get_effect_value_by_ids_tool(
    effect_type_id: int,
    year_id: int,
    metric: str = "annual",
) -> float:  # noqa: D401
    """Fetch a numeric value from *effect_values* using foreign-key IDs.

    Args:
        effect_type_id: ID obtained from :pyfunc:`get_effect_type_id_tool`.
        year_id: ID obtained from :pyfunc:`get_year_id_tool`.
        metric: Name of the metric.  Leave as the default ``"annual"`` for
            this task.

    Returns:
        The stored numeric value as ``float``.
    """

    return get_effect_value_by_ids(effect_type_id, year_id, metric)


@_make_tool
def get_annual_effect_value_tool(effect_code: str, year: int) -> float:  # noqa: D401
    """Convenience wrapper – returns the *annual* value for a code/year pair.

    Args:
        effect_code: Effect-code string (e.g. ``"effects_foreign_ops_tax_credits"``).
        year: Calendar year as an integer.

    Returns:
        Numeric *annual* metric stored in the DB.
    """

    return get_annual_effect_value(effect_code, year)


@_make_tool
def compute_absolute_change_tool(new_value: float, old_value: float) -> float:  # noqa: D401
    """Compute the arithmetic difference between two numbers.

    Args:
        new_value: The more recent or updated numeric value.
        old_value: The baseline or older numeric value.

    Returns:
        ``new_value − old_value`` expressed as a ``float``.
    """

    return compute_absolute_change(new_value, old_value)


@_make_tool
def compute_percentage_change_tool(new_value: float, old_value: float) -> float:  # noqa: D401
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        new_value: The newer figure.
        old_value: The older figure that serves as the base.

    Returns:
        Percentage change calculated as ``((new − old)/|old|) × 100``.
    """

    return compute_percentage_change(new_value, old_value)

# ---------------------------------------------------------------------------
# Supplementary / distraction tools – **not necessary** for optimal solution
# ---------------------------------------------------------------------------


@_make_tool
def get_quarterly_average_tool(effect_code: str, year: int) -> float:  # noqa: D401
    """Return the arithmetic mean of the four quarterly metrics.

    Args:
        effect_code: Effect-code string.
        year: Calendar year.

    Returns:
        Average of quarterly values as ``float``.
    """

    return get_quarterly_average(effect_code, year)


@_make_tool
def list_available_effect_codes_tool() -> List[str]:  # noqa: D401
    """List every effect-code present in the database.

    Returns:
        A list of effect-code strings.
    """

    return list_available_effect_codes()


@_make_tool
def get_macro_indicator_tool(year: int, indicator: str = "gdp") -> float:  # noqa: D401
    """Retrieve a macro-economic indicator (decoy helper).

    Args:
        year: Calendar year.
        indicator: One of ``{"gdp", "cpi", "unemployment_rate"}``.  Defaults
            to ``"gdp"``.

    Returns:
        The requested indicator as a ``float``.
    """

    return get_macro_indicator(year, indicator)


# ---------------------------------------------------------------------------
# Public export consumed by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    # Core helpers required for the correct reasoning chain
    get_effect_type_id_tool,
    get_year_id_tool,
    get_effect_value_by_ids_tool,
    get_annual_effect_value_tool,
    compute_absolute_change_tool,
    compute_percentage_change_tool,
    # Supplementary / noise tools
    get_quarterly_average_tool,
    list_available_effect_codes_tool,
    get_macro_indicator_tool,
]
