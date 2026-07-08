from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helpers implemented in *tools_augmented.py* as **smolagents**
compatible tools.

Every helper function is wrapped with the `@smolagents.tools.tool` decorator
which attaches an OpenAI-function-calling JSON schema that the *smolagents*
runtime needs.  The decorator **requires** that the docstring of the wrapped
function contain a description for each argument, therefore *all* exported
functions include an "Args:" section that names and explains every parameter
as well as a "Returns:" section.

The list variable `TOOLS` – imported by *agent_runner.py* – contains the
wrapped callables in the order expected by the reference agent.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_fiscal_years_with_parameter,
    get_latest_revision_for_parameter_year,
    get_parameter_value_for_year_revision,
    compute_range,
    # supplementary / distraction helpers
    get_parameter_category,
    get_average_parameter_value,
)

###############################################################################
# Primary tools – directly required to solve the task
###############################################################################


@_make_tool
def list_fiscal_years_with_parameter_tool(parameter_name: str) -> List[int]:
    """Return all fiscal years that have *any* revision of *parameter_name*.

    Args:
        parameter_name: The parameter to look up (for example
            ``"expected volatility"``).

    Returns:
        A **sorted** list of fiscal-year integers, e.g. ``[2007, 2008, 2009]``.
    """

    return list_fiscal_years_with_parameter(parameter_name)


@_make_tool
def get_latest_revision_for_parameter_year_tool(year: int, parameter_name: str) -> int:
    """Return the highest revision number stored for *(year, parameter_name)*.

    Args:
        year: Fiscal year of interest (for example ``2009``).
        parameter_name: Name of the parameter (for example
            ``"expected volatility"``).

    Returns:
        The latest revision number as an ``int`` (for example ``2``).
    """

    return get_latest_revision_for_parameter_year(year, parameter_name)


@_make_tool
def get_parameter_value_for_year_revision_tool(
    year: int,
    parameter_name: str,
    revision: Optional[int] = None,
) -> float:
    """Return the value for *parameter_name* in *year* at *revision*.

    Args:
        year: Fiscal year whose value should be retrieved (e.g. ``2008``).
        parameter_name: The parameter to retrieve (e.g. ``"expected volatility"``).
        revision: Specific revision number.  If ``None`` (default), the latest
            revision available in the database is used automatically.

    Returns:
        The numeric value as a ``float``; for expected volatility this is the
        percentage figure (e.g. ``67.2``).
    """

    return get_parameter_value_for_year_revision(year, parameter_name, revision)


@_make_tool
def compute_range_tool(values: List[float]) -> float:
    """Compute the numerical range (``max(values) – min(values)``) of *values*.

    Args:
        values: A list of numeric values.

    Returns:
        The range as a ``float``.
    """

    return compute_range(values)

###############################################################################
# Supplementary / distraction tools – not required for the optimal solution
###############################################################################


@_make_tool
def get_parameter_category_tool(parameter_name: str) -> str:
    """Return the *category* associated with *parameter_name*.

    Args:
        parameter_name: Name of the parameter (e.g. ``"expected volatility"``).

    Returns:
        The category string (e.g. ``"volatility"`` or ``"rate"``).
    """

    return get_parameter_category(parameter_name)


@_make_tool
def get_average_parameter_value_tool(parameter_name: str) -> float:
    """Return the average value of *parameter_name* across years & revisions.

    Args:
        parameter_name: Name of the parameter whose average should be
            calculated.

    Returns:
        The average numeric value as a ``float``.
    """

    return get_average_parameter_value(parameter_name)

###############################################################################
# List of all exported tools (order matters to keep parity with reference code)
###############################################################################

TOOLS = [
    list_fiscal_years_with_parameter_tool,
    get_latest_revision_for_parameter_year_tool,
    get_parameter_value_for_year_revision_tool,
    compute_range_tool,
    # decoys
    get_parameter_category_tool,
    get_average_parameter_value_tool,
]
