from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~
Expose the helper functions implemented in ``tools_augmented.py`` as
*smolagents*-compatible tools.  The ``agent_runner.py`` script imports the
``TOOLS`` list defined in **this** module, therefore the public surface (the
symbol name ``TOOLS`` and its contents) must remain intact.

The *only* change versus the previous, failing version is that every tool’s

docstring now contains **fully-specified argument/return sections** so that
*smolagents* can generate a JSON schema for the function signatures without
raising ``DocstringParsingException``.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level helpers from the synthetic-finance toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_counterparties,
    list_instrument_types,
    get_cash_collateral_received_millions,
    get_cash_collateral_paid_millions,
    get_securities_collateral_received_billions,
    get_securities_collateral_posted_billions,
    millions_to_billions,
    billions_to_dollars,
)

# ---------------------------------------------------------------------------
# Wrapper layer – every helper is wrapped with @_make_tool
# ---------------------------------------------------------------------------


@_make_tool
def list_counterparties_tool() -> List[str]:
    """Return the *names* of **all** counterparties stored in the database.

    Args:
        None
    Returns:
        A list with every counterparty name sorted alphabetically.
    """
    return list_counterparties()


@_make_tool
def list_instrument_types_tool() -> List[str]:
    """Return textual descriptions of **all** instrument types in the DB.

    Args:
        None
    Returns:
        A list containing the description string for each instrument type,
        ordered by the instrument_type_id.
    """
    return list_instrument_types()


@_make_tool
def get_cash_collateral_received_millions_tool(report_date: str, counterparty_name: str) -> float:
    """Return *cash collateral* **received** (in millions USD).

    Args:
        report_date: ISO-formatted date string (e.g. ``"2009-12-31"``).
        counterparty_name: Exact name of the counterparty (e.g. ``"Alpha Bank"``).
    Returns:
        The amount of cash collateral *received* **in millions of U.S. dollars**.
    """
    return get_cash_collateral_received_millions(report_date, counterparty_name)


@_make_tool
def get_cash_collateral_paid_millions_tool(report_date: str, counterparty_name: str) -> float:
    """Return *cash collateral* **paid** (in millions USD).

    Args:
        report_date: ISO date string (YYYY-MM-DD).
        counterparty_name: Name of the counterparty to which collateral was paid.
    Returns:
        The cash collateral *paid* expressed in **millions** of U.S. dollars.
    """
    return get_cash_collateral_paid_millions(report_date, counterparty_name)


@_make_tool
def get_securities_collateral_received_billions_tool(report_date: str, instrument_description: str) -> float:
    """Return *liquid-securities* collateral **received** (in billions USD).

    Args:
        report_date: Reporting date in ISO format (YYYY-MM-DD).
        instrument_description: Textual description of the instrument type
            (e.g. ``"U.S. Treasuries"``).
    Returns:
        Collateral **received** expressed in **billions** of U.S. dollars.
    """
    return get_securities_collateral_received_billions(report_date, instrument_description)


@_make_tool
def get_securities_collateral_posted_billions_tool(report_date: str, instrument_description: str) -> float:
    """Return *liquid-securities* collateral **posted** (in billions USD).

    Args:
        report_date: ISO date string.
        instrument_description: Description of the instrument type.
    Returns:
        Collateral **posted** (a.k.a. delivered) in **billions** of U.S. dollars.
    """
    return get_securities_collateral_posted_billions(report_date, instrument_description)


@_make_tool
def millions_to_billions_tool(amount_mn: float) -> float:
    """Convert an amount from *millions* to *billions* of U.S. dollars.

    Args:
        amount_mn: The monetary amount expressed in **millions** of USD.
    Returns:
        The same amount converted to **billions** of USD (1 000 mn = 1 bn).
    """
    return millions_to_billions(amount_mn)


@_make_tool
def billions_to_dollars_tool(amount_bn: float) -> int:
    """Convert an amount from *billions* of USD to a whole-dollar integer.

    Args:
        amount_bn: Amount expressed in **billions** of U.S. dollars.
    Returns:
        The equivalent amount as an **integer number of U.S. dollars**.
    """
    return billions_to_dollars(amount_bn)


# ---------------------------------------------------------------------------
# List of tool objects consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_counterparties_tool,
    list_instrument_types_tool,
    get_cash_collateral_received_millions_tool,
    get_cash_collateral_paid_millions_tool,
    get_securities_collateral_received_billions_tool,
    get_securities_collateral_posted_billions_tool,
    millions_to_billions_tool,
    billions_to_dollars_tool,
]
