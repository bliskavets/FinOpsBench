from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helpers contained in *tools_augmented.py* as *smolagents* tools.

The smolagents library automatically derives a JSON schema for every tool
from the function signature **and** its docstring.  A *DocstringParsingException*
will be raised if the docstring does not include a short description for the
function *and* an explicit description for **every** argument.  Therefore,
all tools below follow the simple "Google‐style" layout:

Summary line.

Args:
    arg_1: …
    arg_2: …
Returns:
    Whatever the function returns.

At the end of the file a list named ``TOOLS`` is exported; `agent_runner.py`
imports this list and forwards it to ``smolagents.ToolCallingAgent``.
"""

from typing import List, Union

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the *raw* (undecorated) helpers from our synthetic environment
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_customer_segments as _list_customer_segments,
    get_segment_id as _get_segment_id,
    list_available_years as _list_available_years,
    get_year_id as _get_year_id,
    get_containerboard_volume as _get_containerboard_volume,
    calculate_absolute_difference as _calculate_absolute_difference,
    # Distractor helpers – enlarge the action-space for the agent
    get_financial_metric as _get_financial_metric,
    list_production_facilities as _list_production_facilities,
)

###############################################################################
# Core tools – required to solve the containerboard question
###############################################################################


@_make_tool
def list_customer_segments() -> List[str]:
    """Return the names of all *customer segments* stored in the database.

    Args:
    Returns:
        A list with one entry per customer segment (strings).
    """
    return _list_customer_segments()


@_make_tool
def get_segment_id(segment_name: str) -> int:
    """Translate a customer-segment *name* into its surrogate ``segment_id``.

    Args:
        segment_name: Human-readable customer-segment name, for example
            "external domestic and export customers".

    Returns:
        Integer surrogate key that uniquely identifies the segment inside the
        relational database.
    """
    return _get_segment_id(segment_name)


@_make_tool
def list_available_years() -> List[int]:
    """List all fiscal years for which any data exists in the database.

    Args:
    Returns:
        List of fiscal years ordered ascending (e.g. ``[2000, 2001, …]``).
    """
    return _list_available_years()


@_make_tool
def get_year_id(year: int) -> int:
    """Convert a fiscal *year* into its internal ``year_id`` surrogate key.

    Args:
        year: Fiscal year such as ``2003``.

    Returns:
        Integer primary-key representing the requested fiscal year.
    """
    return _get_year_id(year)


@_make_tool
def get_containerboard_volume(year_id: int, segment_id: int) -> int:
    """Return containerboard sales volume (tons) for a given (year, segment).

    Args:
        year_id: Surrogate key obtained from ``get_year_id``.
        segment_id: Surrogate key obtained from ``get_segment_id``.

    Returns:
        Integer tonnage value (number of tons sold).
    """
    return _get_containerboard_volume(year_id, segment_id)


@_make_tool
def calculate_absolute_difference(a: Union[int, float], b: Union[int, float]) -> Union[int, float]:
    """Return the absolute difference ``|a − b|`` between two numbers.

    Args:
        a: First numeric value.
        b: Second numeric value.

    Returns:
        The absolute value of *a − b* (same type as the inputs).
    """
    return _calculate_absolute_difference(a, b)

###############################################################################
# Distractor / supplementary tools – *not* required for the optimal plan
###############################################################################


@_make_tool
def get_financial_metric(year: int, metric_name: str) -> float:
    """Return the value for *metric_name* in *year* from ``financial_metrics``.

    Args:
        year: Fiscal year (e.g. ``2004``).
        metric_name: Name of the financial metric, for example
            "gross_margin".

    Returns:
        Floating-point value representing the metric.  Raises ``ValueError`` if
        no such metric is found.
    """
    return _get_financial_metric(year, metric_name)


@_make_tool
def list_production_facilities() -> List[str]:
    """Return the names of all production facilities (decoy function).

    Args:
    Returns:
        List of facility names.
    """
    return _list_production_facilities()


# ---------------------------------------------------------------------------
# Public collection consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    # Core set
    list_customer_segments,
    get_segment_id,
    list_available_years,
    get_year_id,
    get_containerboard_volume,
    calculate_absolute_difference,
    # Noise
    get_financial_metric,
    list_production_facilities,
]