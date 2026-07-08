from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Public bridge between **tools_augmented.py** – which offers low-level helper
functions over the synthetic Sqlite database – and HuggingFace’s *smolagents*
framework which expects every callable tool to be decorated by
``@smolagents.tools.tool`` **and** to expose a JSON-schema-compliant
docstring.

The latter requirement means *every* argument must be documented in an
``Args:`` section so that *smolagents* can auto-generate the JSON schema.
Failure to do so raises a ``DocstringParsingException`` (see the traceback in
the task description).

All tools that are genuinely useful to solve the assignment – plus a couple of
intentional distractors – are wrapped below.  They are exported in the
``TOOLS`` list which is imported by *agent_runner.py*.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_fiscal_years,
    get_fiscal_year_id,
    list_assumptions_in_category,
    get_assumption_id,
    get_assumption_value,
    compute_percentage_change,
    floor_to_two_decimals,
    #  Distractors ----------------------------------------------------------
    get_macro_indicator,
    list_employee_groups,
)

###############################################################################
# Core – wrappers the agent is expected to call                               #
###############################################################################


@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return every fiscal year stored in the synthetic database (sorted).

    Returns:
        List[int]: Example – ``[2010, 2011, 2012, 2013, ...]``.
    """

    return list_fiscal_years()


@_make_tool
def get_fiscal_year_id_tool(fiscal_year: int) -> int:
    """Translate a public fiscal year into its internal database identifier.

    Args:
        fiscal_year: Calendar / fiscal year expressed as an *integer* –
            for example ``2012``.

    Returns:
        int: Primary-key ID used inside the database for the supplied year.
    """

    return get_fiscal_year_id(fiscal_year)


@_make_tool
def list_assumptions_in_category_tool(category_name: str) -> List[str]:
    """List every assumption that belongs to the specified category.

    Args:
        category_name: Category label such as ``"option_pricing"`` or
            ``"macro"``.

    Returns:
        List[str]: Sorted assumption names in the requested category.
    """

    return list_assumptions_in_category(category_name)


@_make_tool
def get_assumption_id_tool(assumption_name: str) -> int:
    """Convert an assumption’s textual name to its internal identifier.

    Args:
        assumption_name: For instance ``"expected_volatility"``.

    Returns:
        int: Primary-key ID for the supplied assumption.
    """

    return get_assumption_id(assumption_name)


@_make_tool
def get_assumption_value_tool(year_id: int, assumption_id: int) -> float:
    """Retrieve the numeric value for a (year, assumption) pair.

    Args:
        year_id: Internal ID for the fiscal year (see
            :pyfunc:`get_fiscal_year_id_tool`).
        assumption_id: Internal ID for the assumption (see
            :pyfunc:`get_assumption_id_tool`).

    Returns:
        float: The value stored in the database.
    """

    return get_assumption_value(year_id, assumption_id)


@_make_tool
def compute_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value: Baseline numeric value.
        new_value: Comparison numeric value.

    Returns:
        float: ``((new_value - old_value) / old_value) * 100``.
    """

    return compute_percentage_change(old_value, new_value)


@_make_tool
def floor_to_two_decimals_tool(value: float) -> float:
    """Floor a floating-point number to two decimal places.

    Args:
        value: Raw numeric input (e.g. ``3.957``).

    Returns:
        float: Value truncated to two decimals (e.g. ``3.95``).
    """

    return floor_to_two_decimals(value)

###############################################################################
# Supplementary / distractor tools                                            #
###############################################################################


@_make_tool
def get_macro_indicator_tool(year: int, indicator_name: str) -> float:
    """Fetch a macro-economic indicator – included mainly as a distractor.

    Args:
        year: Fiscal / calendar year.
        indicator_name: Name of the indicator, for example ``"GDP_Growth"``.

    Returns:
        float: Numeric value of the requested macro indicator.
    """

    return get_macro_indicator(year, indicator_name)


@_make_tool
def list_employee_groups_tool() -> List[str]:
    """Return the names of employee groups (pure distraction).

    Returns:
        List[str]: For example ``["Executive", "Management", "Staff"]``.
    """

    return list_employee_groups()

###############################################################################
# Public export                                                               #
###############################################################################

TOOLS = [
    list_fiscal_years_tool,
    get_fiscal_year_id_tool,
    list_assumptions_in_category_tool,
    get_assumption_id_tool,
    get_assumption_value_tool,
    compute_percentage_change_tool,
    floor_to_two_decimals_tool,
    # Distractors ----------------------------------------------------------
    get_macro_indicator_tool,
    list_employee_groups_tool,
]
