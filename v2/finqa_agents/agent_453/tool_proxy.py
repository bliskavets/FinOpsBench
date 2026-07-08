from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the domain helpers implemented in *tools_augmented.py* as
LLM-callable tools compatible with HuggingFace’s *smolagents* library.
The agent_runner.py script will import the ``TOOLS`` list defined here
and pass it straight into a ``ToolCallingAgent``.

Any function wrapped with ``@_make_tool`` must have a properly formatted
NumPy-style or Google-style docstring so that *smolagents* can auto-derive
the JSON schema for the tool.  Each argument therefore **must** be
listed in an "Args:" section.
"""

from typing import List, Tuple, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying business-logic helpers (database access, math, …)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_venture_id_by_name,
    list_dividend_years_for_venture,
    get_dividend_local,
    convert_to_usd,
    calculate_percentage_growth,
    # noise / supplementary helpers
    get_average_fx_rate,
    list_ventures_by_country,
)

# ---------------------------------------------------------------------------
# Core tools required to solve the target problem
# ---------------------------------------------------------------------------


@_make_tool
def get_venture_id_by_name_tool(venture_name: str) -> int:  # noqa: D401
    """Return the primary-key id for a venture.

    Args:
        venture_name: Exact *case-sensitive* name of the venture.
    Returns:
        Integer id used internally by the database.
    """

    return get_venture_id_by_name(venture_name)


@_make_tool
def list_dividend_years_for_venture_tool(venture_id: int) -> List[int]:  # noqa: D401
    """List fiscal years in which the venture paid a dividend.

    Args:
        venture_id: Numeric id previously obtained from
            ``get_venture_id_by_name_tool``.
    Returns:
        Sorted list of fiscal years (integers).
    """

    return list_dividend_years_for_venture(venture_id)


@_make_tool
def get_dividend_local_tool(venture_id: int, fiscal_year: int) -> List:  # noqa: D401
    """Fetch the dividend in the venture’s local currency.

    Args:
        venture_id: Numeric id of the venture.
        fiscal_year: Four-digit fiscal year (e.g. 2010).
    Returns:
        Two-element list ``[amount_local, currency_code]`` where
        ``amount_local`` is a float (millions) and ``currency_code`` is an
        ISO string such as "CNY".
    """

    amount, currency = get_dividend_local(venture_id, fiscal_year)
    return [amount, currency]


@_make_tool
def convert_to_usd_tool(amount_local: float, currency: str, fiscal_year: int) -> float:  # noqa: D401
    """Convert *amount_local* to USD using the stored annual FX rate.

    Args:
        amount_local: Value expressed in the original currency (millions).
        currency: ISO 3-letter currency code of *amount_local*.
        fiscal_year: Fiscal year whose average FX rate should be applied.
    Returns:
        Equivalent USD amount (millions, rounded to one decimal place).
    """

    return convert_to_usd(amount_local, currency, fiscal_year)


@_make_tool
def calculate_percentage_growth_tool(old_value: float, new_value: float) -> float:  # noqa: D401
    """Compute percentage growth from *old_value* to *new_value*.

    Args:
        old_value: Starting amount (base value).
        new_value: Ending amount to compare against *old_value*.
    Returns:
        Growth percentage rounded to one decimal place.
    """

    return calculate_percentage_growth(old_value, new_value)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools (not needed for the main answer)
# ---------------------------------------------------------------------------


@_make_tool
def get_average_fx_rate_tool(currency: str, start_year: int, end_year: int) -> float:  # noqa: D401
    """Return the average USD conversion rate during *start_year*–*end_year*.

    Args:
        currency: ISO 3-letter code (e.g. "EUR").
        start_year: First fiscal year in the averaging window.
        end_year: Last fiscal year in the averaging window (inclusive).
    Returns:
        Average FX rate (float) rounded to four decimals.
    """

    return get_average_fx_rate(currency, start_year, end_year)


@_make_tool
def list_ventures_by_country_tool(country: str) -> List[str]:  # noqa: D401
    """List names of all ventures operating in *country*.

    Args:
        country: Country name as stored in the database (e.g. "China").
    Returns:
        Alphabetically sorted list of venture names.
    """

    return list_ventures_by_country(country)


# ---------------------------------------------------------------------------
# Public tool registry expected by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    # Essential tools for the dividend-growth task
    get_venture_id_by_name_tool,
    list_dividend_years_for_venture_tool,
    get_dividend_local_tool,
    convert_to_usd_tool,
    calculate_percentage_growth_tool,
    # Extras / noise
    get_average_fx_rate_tool,
    list_ventures_by_country_tool,
]
