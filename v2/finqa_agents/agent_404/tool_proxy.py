from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
A very small shim that exposes the *exact* same helpers defined in
`tools_augmented.py` to the HuggingFace *smolagents* runtime.  Each helper is
wrapped with `@_make_tool`, turning the plain Python function into a
`smolagents.Tool` object that can be called by the LLM.

IMPORTANT:
    The arguments of every tool are annotated only with JSON-serialisable
    Python types (``str``, ``int``, ``float``, ``bool``, ``list``, ``dict``).
    Using complex generics such as ``List[Dict[str, Any]]`` would lead the
    OpenAI function-calling endpoint to reject the schema ("any is not valid …").
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Re-exported domain logic (does the real work)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_instruments,
    get_instrument_id,
    list_hedge_records_for_instrument,
    filter_records_by_date,
    filter_records_by_designation,
    extract_notional_amount,
    compute_absolute_difference,
    list_undesignated_instruments,  # ← decoy / distraction
)

###############################################################################
# Tool wrappers – docstrings follow Google-style (required by *smolagents*)
###############################################################################

@_make_tool
def list_all_instruments_tool(as_of_date: str) -> List[str]:
    """Return instrument names that have *any* hedge record on *as_of_date*.

    Args:
        as_of_date: ISO-formatted date string (YYYY-MM-DD).

    Returns:
        Alphabetically sorted list of instrument names.
    """
    return list_all_instruments(as_of_date)


@_make_tool
def list_undesignated_instruments_tool(as_of_date: str) -> List[str]:
    """Return instruments that are *undesignated* on the given date (decoy).

    Args:
        as_of_date: ISO date string (YYYY-MM-DD).

    Returns:
        List of instrument names whose ``designation_type`` equals
        ``'undesignated'`` for the specified date.
    """
    return list_undesignated_instruments(as_of_date)


@_make_tool
def get_instrument_id_tool(instrument_name: str) -> int:
    """Translate *instrument_name* into its internal primary-key id.

    Args:
        instrument_name: Exact instrument name string.

    Returns:
        Integer primary-key identifier inside the database.
    """
    return get_instrument_id(instrument_name)


@_make_tool
def list_hedge_records_for_instrument_tool(instrument_id: int) -> List[dict]:
    """Fetch **all** hedge records (any date/designation) for an instrument.

    Args:
        instrument_id: Primary-key id obtained via ``get_instrument_id_tool``.

    Returns:
        List of dictionaries with keys::
            id, instrument_id, designation_type, notional_amount_million, as_of_date
    """
    return list_hedge_records_for_instrument(instrument_id)


@_make_tool
def filter_records_by_date_tool(records: List[dict], wanted_date: str) -> List[dict]:
    """Keep only the hedge records whose ``as_of_date`` equals *wanted_date*.

    Args:
        records: List of hedge-record dictionaries.
        wanted_date: ISO date string (YYYY-MM-DD) used for filtering.

    Returns:
        Filtered list containing only records that match *wanted_date*.
    """
    return filter_records_by_date(records, wanted_date)


@_make_tool
def filter_records_by_designation_tool(records: List[dict], allowed_designations: List[str]) -> List[dict]:
    """Filter hedge records so that only specified ``designation_type`` values stay.

    Args:
        records: List of hedge-record dictionaries.
        allowed_designations: List of acceptable designation types, e.g.
            ``["fair_value", "cash_flow"]``.

    Returns:
        Subset of *records* whose ``designation_type`` is in *allowed_designations*.
    """
    return filter_records_by_designation(records, allowed_designations)


@_make_tool
def extract_notional_amount_tool(record: dict) -> float:
    """Extract the ``notional_amount_million`` from a single hedge record.

    Args:
        record: One hedge-record dictionary (as returned by previous tools).

    Returns:
        Numeric notional amount, expressed in millions (float).
    """
    return extract_notional_amount(record)


@_make_tool
def compute_absolute_difference_tool(val1: float, val2: float) -> int:
    """Return ``|val1 − val2|`` rounded to the nearest integer.

    Args:
        val1: First numeric value (float).
        val2: Second numeric value (float).

    Returns:
        Absolute difference, rounded, in millions (int).
    """
    return compute_absolute_difference(val1, val2)


# ---------------------------------------------------------------------------
# Public export consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    # discovery / distraction
    list_all_instruments_tool,
    list_undesignated_instruments_tool,  # decoy
    # id & record retrieval
    get_instrument_id_tool,
    list_hedge_records_for_instrument_tool,
    # filtering helpers
    filter_records_by_date_tool,
    filter_records_by_designation_tool,
    # numeric helpers
    extract_notional_amount_tool,
    compute_absolute_difference_tool,
]
