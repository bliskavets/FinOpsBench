from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the very same helper functions contained in *tools_augmented.py* as
JSON-schema compatible **smolagents** tools, so that they can be consumed by
`agent_runner.py`.

The ``smolagents.tools.tool`` decorator (imported as ``_make_tool``) inspects
both the function *signature* and its *docstring* to auto-generate an OpenAI
function-calling schema.  Every parameter appearing in the signature **must**
be documented in the docstring; otherwise an exception is raised at import
(time).  The previous version of this file omitted those parameter
descriptions, which led to a
`smolagents._function_type_hints_utils.DocstringParsingException`.

This revised version adds full Google-style docstrings for every wrapper so the
schema can be built successfully.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_available_instruments,
    get_instrument_id,
    get_fiscal_year_id,
    fetch_one_day_var,
    compute_difference,
    get_random_commentary,
)

###############################################################################
# Wrapper functions – one per underlying helper (now with complete docstrings)
###############################################################################


@_make_tool
def list_available_instruments_tool() -> List[str]:
    """Return every instrument name stored in the database.

    Returns:
        List[str]: Instrument names sorted alphabetically.
    """

    return list_available_instruments()


@_make_tool
def get_instrument_id_tool(instrument_name: str) -> int:  # noqa: D401
    """Translate an instrument name into its internal identifier.

    Args:
        instrument_name (str): Human-readable instrument name, e.g.
            ``"interest rate instruments"``.

    Returns:
        int: Primary-key value from the *instrument_type* table.
    """

    return get_instrument_id(instrument_name)


@_make_tool
def get_fiscal_year_id_tool(year: int) -> int:
    """Return the database identifier for a fiscal year.

    Args:
        year (int): Four-digit fiscal year (e.g. ``2018``).

    Returns:
        int: Primary-key value from the *fiscal_year* table.
    """

    return get_fiscal_year_id(year)


@_make_tool
def fetch_one_day_var_tool(instrument_id: int, fiscal_year_id: int) -> float:
    """Fetch the one-day VaR fair-value impact for a given instrument/year.

    Args:
        instrument_id (int): Identifier produced by ``get_instrument_id_tool``.
        fiscal_year_id (int): Identifier produced by ``get_fiscal_year_id_tool``.

    Returns:
        float: Fair-value impact expressed in millions of USD.
    """

    return fetch_one_day_var(instrument_id, fiscal_year_id)


@_make_tool
def compute_difference_tool(new_value: float, old_value: float) -> float:
    """Compute *new_value − old_value* rounded to one decimal place.

    Args:
        new_value (float): The more recent value (e.g. 2018 figure).
        old_value (float): The prior-year value (e.g. 2017 figure).

    Returns:
        float: The difference rounded to one decimal place.
    """

    return compute_difference(new_value, old_value)


@_make_tool
def get_random_commentary_tool(instrument_name: str) -> str:
    """Return a random qualitative remark for an instrument (distraction).

    Args:
        instrument_name (str): Instrument category name.

    Returns:
        str: A randomly-selected commentary line.
    """

    return get_random_commentary(instrument_name)

###############################################################################
# Public export consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_available_instruments_tool,
    get_instrument_id_tool,
    get_fiscal_year_id_tool,
    fetch_one_day_var_tool,
    compute_difference_tool,
    get_random_commentary_tool,  # distraction tool
]
