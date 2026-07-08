from __future__ import annotations
"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose a list named ``TOOLS`` that holds *smolagents*-compatible tool
wrappers around the helper functions defined in ``tools_augmented.py``.
Each wrapper forwards its inputs verbatim to the real implementation and
is decorated with ``@smolagents.tools.tool`` so the library can auto-
generate a JSON schema for the function signature.

IMPORTANT:  *smolagents* requires that **every parameter** mentioned in the
Python signature is also documented under an ``Args:`` section of the
function doc-string.  Failure to do so raises
``DocstringParsingException`` – exactly the error that prompted this
rewrite.  Consequently, all doc-strings below explicitly list and describe
all parameters as well as the return value.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    average_monthly_value,
    calculate_percentage_change,
    compare_total_return,
    format_percentage,
    get_annual_closing_value,
    get_dividend_yield,
    get_index_id_by_name,
    list_all_indices,
)

###############################################################################
# Core tools – required to solve the main task                                #
###############################################################################


@_make_tool
def get_index_id_by_name_tool(index_name: str) -> int:  # noqa: D401
    """Return the internal numeric identifier for *index_name*.

    Args:
        index_name: Human-readable name of the index (e.g., ``"S&P 500"``).

    Returns:
        Integer ``index_id`` used by the SQLite database.
    """

    return get_index_id_by_name(index_name)


@_make_tool
def get_annual_closing_value_tool(index_id: int, year: int) -> float:  # noqa: D401
    """Fetch the *rebased* annual closing value for an index and year.

    Args:
        index_id: Numeric identifier of the index (as returned by
            :pyfunc:`get_index_id_by_name_tool`).
        year: Four-digit calendar year (e.g., ``2016``).

    Returns:
        The closing value rebased to **100** in the base year.
    """

    return get_annual_closing_value(index_id, year)


@_make_tool
def calculate_percentage_change_tool(start_value: float, end_value: float) -> float:  # noqa: D401
    """Compute the percentage change from *start_value* to *end_value*.

    Args:
        start_value: Numeric value at the beginning of the interval.
        end_value: Numeric value at the end of the interval.

    Returns:
        Percentage change expressed as a ``float`` (e.g., ``98.2``).
    """

    return calculate_percentage_change(start_value, end_value)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:  # noqa: D401
    """Format *value* as a percentage string.

    Args:
        value: Numeric percentage to format (e.g., ``98.23``).
        decimals: Number of decimal places to include.  Defaults to ``1``.

    Returns:
        A string representation such as ``"98.2%"``.
    """

    return format_percentage(value, decimals)

###############################################################################
# Supplementary / distraction tools – not needed for the optimal plan        #
###############################################################################


@_make_tool
def list_all_indices_tool() -> List[str]:  # noqa: D401
    """Return every index name stored in the synthetic database.

    Args:
        None

    Returns:
        Alphabetically sorted list of index names.
    """

    return list_all_indices()


@_make_tool
def get_dividend_yield_tool(index_name: str, year: int) -> float:  # noqa: D401
    """Return the dividend yield for a given index and year.

    Args:
        index_name: Name of the index (e.g., ``"S&P 500"``).
        year: Four-digit calendar year (e.g., ``2014``).

    Returns:
        Dividend yield expressed as a percentage (``float``).
    """

    return get_dividend_yield(index_name, year)


@_make_tool
def average_monthly_value_tool(index_name: str, year: int) -> float:  # noqa: D401
    """Return the average of the 12 monthly values for an index in a year.

    Args:
        index_name: Name of the index to inspect.
        year: Calendar year of interest.

    Returns:
        Average monthly value rounded to two decimals.
    """

    return average_monthly_value(index_name, year)


@_make_tool
def compare_total_return_tool(index_name_a: str, index_name_b: str, year: int) -> str:  # noqa: D401
    """Compare total return of two indices for a specific year.

    Args:
        index_name_a: Name of the first index.
        index_name_b: Name of the second index.
        year: Calendar year for which to perform the comparison.

    Returns:
        Human-readable sentence describing which index out-performed.
    """

    return compare_total_return(index_name_a, index_name_b, year)

###############################################################################
# Public export – this is what *agent_runner.py* imports                      #
###############################################################################

TOOLS = [
    get_index_id_by_name_tool,
    get_annual_closing_value_tool,
    calculate_percentage_change_tool,
    format_percentage_tool,
    list_all_indices_tool,
    get_dividend_yield_tool,
    average_monthly_value_tool,
    compare_total_return_tool,
]
