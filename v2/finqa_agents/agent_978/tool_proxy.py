"""tool_proxy.py – glue layer between the *raw* helper functions that
live in tools_augmented.py and HuggingFace's *smolagents* function-calling
API.  
The file exposes a single public variable – ``TOOLS`` – that is imported by
agent_runner.py.  It contains the full list of Tool objects created via the
@_make_tool decorator and therefore can be passed straight into
``ToolCallingAgent``.
"""

from __future__ import annotations

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level helper functions implemented for the synthetic finance scenario
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_entities,
    get_entity_id,
    get_obligation_components,
    get_total_obligation,
    get_obligations_for_year,
    get_fx_rate,
    convert_amount,
)

###############################################################################
#  Wrap each helper with @_make_tool so that *smolagents* can auto-generate
#  the JSON schema required for OpenAI-function calling.
###############################################################################

@_make_tool
def list_entities_tool() -> List[str]:
    """Return every entity name that exists in the database.

    Returns:
        List[str]: Alphabetically sorted entity names (case preserved).
    """

    return list_entities()


@_make_tool
def get_entity_id_tool(name: str) -> int:
    """Return the internal identifier (primary-key) for a given entity.

    Args:
        name (str): Name of the entity, case-insensitive (e.g. "bank").

    Returns:
        int: Numerical ID of the entity inside the DB.
    """

    return get_entity_id(name)


@_make_tool
def get_obligation_components_tool(entity_name: str, year: int) -> List[Tuple[str, float]]:
    """Return component-level obligation rows for *entity_name* in *year*.

    Args:
        entity_name (str): Entity whose obligation components are requested.
        year (int): Fiscal year – use ``9999`` for the "thereafter" bucket.

    Returns:
        List[Tuple[str, float]]: Tuples of ``(component, amount_millions)``.
    """

    return get_obligation_components(entity_name, year)


@_make_tool
def get_total_obligation_tool(entity_name: str, year: int) -> float:
    """Return the *total* obligation for an entity in a specific year.

    Args:
        entity_name (str): Entity label (case-insensitive).
        year (int): Fiscal year.

    Returns:
        float: Total obligation expressed in **millions of USD**.
    """

    return get_total_obligation(entity_name, year)


@_make_tool
def get_obligations_for_year_tool(year: int) -> List[Tuple[str, float]]:
    """Return total obligations for *all* entities in the given year.

    Args:
        year (int): Fiscal year.

    Returns:
        List[Tuple[str, float]]: Each tuple is ``(entity_name, amount_millions)``.
    """

    return get_obligations_for_year(year)


# ---------------------------------------------------------------------------
# FX helpers (likely unnecessary for the core task but exposed for completeness)
# ---------------------------------------------------------------------------

@_make_tool
def get_fx_rate_tool(date: str, currency: str) -> float:
    """Return the USD-per-unit FX rate for *currency* on *date*.

    Args:
        date (str): Calendar date formatted as ``YYYY-MM-DD``.
        currency (str): ISO 4217 currency code, e.g. "EUR".

    Returns:
        float: Quoted USD rate for the currency on the specified date.
    """

    return get_fx_rate(date, currency)


@_make_tool
def convert_amount_tool(amount: float, from_currency: str, to_currency: str, date: str) -> float:
    """Convert *amount* from *from_currency* into *to_currency* on *date*.

    Args:
        amount (float): Monetary amount expressed in *from_currency*.
        from_currency (str): ISO 4217 source currency code.
        to_currency (str): ISO 4217 target currency code.  Currently must be
            "USD"; any other target will raise ``NotImplementedError``.
        date (str): Conversion date in the format ``YYYY-MM-DD``.

    Returns:
        float: Amount converted into *to_currency*.
    """

    return convert_amount(amount, from_currency, to_currency, date)


# ---------------------------------------------------------------------------
# Public export expected by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_entities_tool,
    get_entity_id_tool,
    get_obligation_components_tool,
    get_total_obligation_tool,
    get_obligations_for_year_tool,
    get_fx_rate_tool,
    convert_amount_tool,
]