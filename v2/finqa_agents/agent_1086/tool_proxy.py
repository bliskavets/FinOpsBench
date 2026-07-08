from __future__ import annotations

"""tool_proxy.py

Expose every helper from ``tools_augmented.py`` as a *smolagents* **tool**.
The list of wrapped callables is exported as the public constant ``TOOLS`` so
that ``agent_runner.py`` can import and pass it to ``ToolCallingAgent``.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# -----------------------------------------------------------------------------
# Undecorated, domain-specific helpers
# -----------------------------------------------------------------------------
from tools_augmented import (
    fetch_issuer_id,
    fetch_instrument_id,
    list_issuance_amounts,
    aggregate_amounts,
    list_all_issuers,
    list_instruments_for_issuer,
    thousand_to_absolute,
)

# -----------------------------------------------------------------------------
# 1. Thin @_make_tool wrappers with **fully specified docstrings** so that
#    *smolagents* can autogenerate JSON schemas without errors.
# -----------------------------------------------------------------------------


@_make_tool
def fetch_issuer_id_tool(issuer_name: str) -> Optional[int]:
    """Return the internal numeric ``issuer_id`` for a given issuer.

    Args:
        issuer_name: Exact legal name of the issuer (for example,
            ``"Kilimanjaro Re Ltd."``).

    Returns:
        The integer primary key of the issuer if it exists; otherwise ``None``.
    """

    return fetch_issuer_id(issuer_name)


@_make_tool
def fetch_instrument_id_tool(instrument_type: str) -> Optional[int]:
    """Return the internal numeric ``instrument_id`` for an instrument type.

    Args:
        instrument_type: Instrument category string such as ``"notes"`` or
            ``"reinsurance"``.

    Returns:
        The integer primary key of the instrument type if it exists; otherwise
        ``None``.
    """

    return fetch_instrument_id(instrument_type)


@_make_tool
def list_issuance_amounts_tool(
    issuer_id: int,
    instrument_id: int,
    start_year: int,
    end_year: int,
) -> List[int]:
    """List issuance amounts that satisfy **all** supplied filters.

    Args:
        issuer_id: Numeric primary key of the issuer obtained via
            :pyfunc:`fetch_issuer_id_tool`.
        instrument_id: Numeric primary key of the instrument type obtained via
            :pyfunc:`fetch_instrument_id_tool`.
        start_year: First fiscal year to include **(inclusive)**.
        end_year: Last fiscal year to include **(inclusive)**.

    Returns:
        A list of integers, each representing an ``amount_thousand`` value
        recorded in the database.  All numbers are expressed *in thousands of
        US dollars* exactly as stored in the source data.
    """

    return list_issuance_amounts(issuer_id, instrument_id, start_year, end_year)


@_make_tool
def aggregate_amounts_tool(amounts: List[int]) -> int:
    """Return the arithmetic sum of all values in *amounts*.

    Args:
        amounts: List of integers (each in *thousands* of USD) that should be
            summed together.

    Returns:
        The integer sum of the supplied amounts – still expressed in thousands
        of US dollars.
    """

    return aggregate_amounts(amounts)


# -----------------------------------------------------------------------------
# Optional / exploratory helpers – they are *not* required for the optimal
# chain-of-thought but are made available to the agent for completeness.
# -----------------------------------------------------------------------------


@_make_tool
def list_all_issuers_tool() -> List[str]:
    """Return an alphabetically sorted list of every issuer name in the DB.

    Args:
        None

    Returns:
        A list of issuer names as strings.
    """

    return list_all_issuers()


@_make_tool
def list_instruments_for_issuer_tool(issuer_id: int) -> List[str]:
    """List every distinct ``instrument_type`` ever issued by *issuer_id*.

    Args:
        issuer_id: Numeric primary key corresponding to a row in the ``issuers``
            table.

    Returns:
        A list of instrument type strings (e.g., ``["notes", "reinsurance"]``).
    """

    return list_instruments_for_issuer(issuer_id)


@_make_tool
def thousand_to_absolute_tool(amount_thousand: int) -> int:
    """Convert a value expressed *in thousands* of USD to absolute dollars.

    Args:
        amount_thousand: Amount in thousands of dollars (e.g., ``450000``).

    Returns:
        The absolute dollar value (e.g., ``450000000``).
    """

    return thousand_to_absolute(amount_thousand)


# -----------------------------------------------------------------------------
# 2. Public export – list of tools passed to *smolagents*.
# -----------------------------------------------------------------------------

TOOLS = [
    fetch_issuer_id_tool,
    fetch_instrument_id_tool,
    list_issuance_amounts_tool,
    aggregate_amounts_tool,
    # Supplementary helpers
    list_all_issuers_tool,
    list_instruments_for_issuer_tool,
    thousand_to_absolute_tool,
]
