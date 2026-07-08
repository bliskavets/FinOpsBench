from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the *business* functions implemented in ``tools_augmented.py`` as
smolagents-compatible tools.  Each wrapper is decorated with
``@_make_tool`` and contains a *fully-specified* docstring so that
``smolagents`` can successfully create a JSON schema for function calls.

Every argument appearing in the wrapper signature is explicitly described
under an ``Args:`` section, and the return value is documented under a
``Returns:`` section – this satisfies the docstring parser used by the
library (failure to do so raises ``DocstringParsingException``).
"""

from typing import List, Dict, Optional, Any

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    # Core business tools
    get_category_id,
    get_commitment_base_record,
    get_adjustment_values,
    # Numeric utilities
    compute_sum,
    compute_ratio,
    # Distractors
    list_all_categories,
    get_fx_rate,
    list_macro_scenarios,
)

###############################################################################
# Core business-logic tools
###############################################################################


@_make_tool
def get_category_id_tool(category_name: str) -> Optional[int]:
    """Return the numeric identifier for a commitment category.

    Args:
        category_name: Human-readable name of the commitment category 
            (e.g., "Wholesale Lending").

    Returns:
        The integer ``id`` associated with *category_name* in the
        ``categories`` table, or ``None`` if the category does not exist.
    """

    return get_category_id(category_name)


@_make_tool
def get_commitment_base_record_tool(category_id: int, year: int) -> Optional[Dict[str, Any]]:
    """Retrieve the *base* commitment record for a given category & year.

    Args:
        category_id: Numeric identifier of the commitment category.
        year: Four-digit fiscal year (e.g., ``2010``).

    Returns:
        A dictionary with keys ``id``, ``category_id``, ``year`` and
        ``base_amount_billion`` describing the base record, or ``None`` if no
        record exists.
    """

    return get_commitment_base_record(category_id, year)


@_make_tool
def get_adjustment_values_tool(base_id: int) -> List[float]:
    """Return all adjustment amounts linked to a *base* record.

    Args:
        base_id: Primary-key identifier of the row in ``commitment_base`` to
            which adjustments are attached.

    Returns:
        A list of *float* values (billions of USD) representing every
        adjustment applied to the specified base record.  The list may be
        empty if no adjustments exist.
    """

    return get_adjustment_values(base_id)


###############################################################################
# Numeric utility wrappers
###############################################################################


@_make_tool
def compute_sum_tool(numbers: List[float]) -> float:
    """Return the arithmetic sum of a list of numbers.

    Args:
        numbers: A list containing numeric (float or int) values to be summed.

    Returns:
        The arithmetic sum as a *float*.
    """

    return compute_sum(numbers)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float, precision: int = 2) -> str:
    """Compute *numerator ÷ denominator* and truncate to *precision* decimals.

    Args:
        numerator: The dividend – value that appears on the top of the ratio.
        denominator: The divisor – value that appears on the bottom of the
            ratio.  Must be non-zero or a ``ZeroDivisionError`` will be
            raised by the underlying implementation.
        precision: Number of decimal places to keep **after truncation**
            (default = 2).

    Returns:
        A string representation of the truncated ratio with trailing zeros
        and dangling decimal points removed (e.g., "0.9", "1").
    """

    return compute_ratio(numerator, denominator, precision)


###############################################################################
# Supplementary / distractor tools
###############################################################################


@_make_tool
def list_all_categories_tool() -> List[str]:
    """List the names of *all* commitment categories present in the database.

    Args:
        None

    Returns:
        A list of category names as strings.
    """

    return list_all_categories()


@_make_tool
def get_fx_rate_tool(currency: str) -> Optional[float]:
    """Fetch the latest FX rate to USD for a given ISO currency code.

    Args:
        currency: Three-letter ISO currency code, case-insensitive (e.g.,
            "EUR", "jpy").

    Returns:
        The spot rate expressed as *currency per USD*, or ``None`` if the code
        is not present in the database.
    """

    return get_fx_rate(currency)


@_make_tool
def list_macro_scenarios_tool() -> List[Dict[str, Any]]:
    """Return a catalogue of macro-economic scenarios (informational only).

    Args:
        None

    Returns:
        A list of dictionaries where each dict contains keys such as ``id``,
        ``name``, ``gdp_growth`` and ``unemployment``.
    """

    return list_macro_scenarios()


###############################################################################
# Aggregate all wrapped tools into a list consumed by ``agent_runner.py``
###############################################################################

TOOLS = [
    # Core business tools
    get_category_id_tool,
    get_commitment_base_record_tool,
    get_adjustment_values_tool,
    # Numeric utilities
    compute_sum_tool,
    compute_ratio_tool,
    # Distractor / supplementary tools
    list_all_categories_tool,
    get_fx_rate_tool,
    list_macro_scenarios_tool,
]
