from __future__ import annotations

"""tool_proxy.py
Expose the exact same toolset defined in *tools_augmented.py* but wrapped with
`@smolagents.tools.tool` so that they can be consumed by a
`smolagents.ToolCallingAgent` (see *agent_runner.py*).  Each wrapper’s docstring
contains *explicit* parameter documentation – a strict requirement of the
`smolagents` JSON-schema generator.
"""

from typing import List, Optional, Union

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    # Core helpers required for the gold reasoning path
    get_fiscal_year_id,
    get_ratio_type_id,
    fetch_capital_ratio_by_ids,
    compute_difference,
    format_percentage,
    # Extra distraction helpers (not needed but exposed anyway)
    get_macro_indicator,
    list_available_macro_indicators,
)

###############################################################################
# Core tool wrappers                                                          #
###############################################################################


@_make_tool
def get_fiscal_year_id_tool(year: int) -> int:  # noqa: D401 – simple helper
    """Return the internal database identifier for a fiscal *year*.

    Args:
        year: Calendar fiscal year, for example ``2009``.

    Returns:
        Surrogate primary-key value from the ``fiscal_years`` table that
        corresponds to the supplied *year*.
    """

    return get_fiscal_year_id(year)


@_make_tool
def get_ratio_type_id_tool(ratio_code: str) -> int:
    """Translate a ratio *code* (e.g. ``"tier_1_capital"``) to its ID.

    Args:
        ratio_code: Machine-readable ratio identifier such as
            ``"tier_1_capital"`` or ``"leverage"``.

    Returns:
        Surrogate primary-key value from the ``ratio_types`` lookup table.
    """

    return get_ratio_type_id(ratio_code)


@_make_tool
def fetch_capital_ratio_by_ids_tool(year_id: int, ratio_type_id: int) -> float:
    """Fetch a numeric capital-ratio value using foreign-key identifiers.

    Args:
        year_id: ID obtained via :pyfunc:`get_fiscal_year_id_tool`.
        ratio_type_id: ID obtained via :pyfunc:`get_ratio_type_id_tool`.

    Returns:
        Capital-ratio value expressed as a *percentage* (e.g. ``11.67``).
    """

    return fetch_capital_ratio_by_ids(year_id, ratio_type_id)


@_make_tool
def compute_difference_tool(new_value: Union[int, float], old_value: Union[int, float]) -> float:
    """Return ``new_value – old_value`` rounded to two decimal places.

    Args:
        new_value: The more recent or *new* numeric value.
        old_value: The earlier or *old* numeric value to subtract.

    Returns:
        Arithmetic difference rounded to two decimals.
    """

    return compute_difference(new_value, old_value)


@_make_tool
def format_percentage_tool(change_value: Union[int, float]) -> str:
    """Format a numeric delta into Citigroup’s disclosure-style percentage string.

    Args:
        change_value: Numeric change value (e.g. ``-0.25``) representing
            percentage-point movement.

    Returns:
        Formatted percentage string such as ``"-.25%"`` or ``"0.40%"``.
    """

    return format_percentage(change_value)

###############################################################################
# Distractor / supplementary wrappers                                         #
###############################################################################


@_make_tool
def get_macro_indicator_tool(year: int, indicator_code: str) -> Optional[float]:
    """Return a macro-economic indicator value.  (Irrelevant to the main task.)

    Args:
        year: Calendar year for which the indicator is requested.
        indicator_code: Indicator key such as ``"gdp_growth"`` or ``"inflation"``.

    Returns:
        Numeric value of the indicator, or ``None`` if it does not exist in
        the database.
    """

    return get_macro_indicator(year, indicator_code)


@_make_tool
def list_available_macro_indicators_tool() -> List[str]:
    """List all distinct macro-economic indicator codes present in the database.

    Args:
        None

    Returns:
        A list of indicator code strings, e.g. ``["gdp_growth", "inflation"]``.
    """

    return list_available_macro_indicators()

###############################################################################
# Public export – this is what *agent_runner.py* imports                      #
###############################################################################

TOOLS = [
    # Essential tools for the optimal reasoning path
    get_fiscal_year_id_tool,
    get_ratio_type_id_tool,
    fetch_capital_ratio_by_ids_tool,
    compute_difference_tool,
    format_percentage_tool,
    # Supplemental / distraction tools
    get_macro_indicator_tool,
    list_available_macro_indicators_tool,
]
