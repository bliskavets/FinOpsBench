from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Exposes a list called ``TOOLS`` containing *smolagents*-compatible Tool
objects that wrap the helper functions in ``tools_augmented.py``.

The agent_runner.py script simply does:

    from tool_proxy import TOOLS

and passes this list to ``ToolCallingAgent``.  Each wrapper below is
adorned with ``@smolagents.tools.tool``; this decorator inspects the
function’s **signature _and its docstring_** to build the JSON schema
required for OpenAI-style function calling.  Because of this, every
argument is explicitly documented in an ``Args:`` block and a ``Returns:``
section is provided as well.
"""

###############################################################################
# Imports
###############################################################################
import os
from typing import List, Dict, Any

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    lookup_issuer_id,
    list_security_issuance_ids,
    filter_issuance_ids_by_period,
    list_note_ids_from_issuances,
    get_note_details,
    sum_face_values_thousand,
    convert_thousand_to_usd,
    count_total_issuances_for_issuer,
)

# ---------------------------------------------------------------------------
# Ensure the underlying SQLite DB exists (idempotent safeguard)
# ---------------------------------------------------------------------------
if not os.path.exists("synthetic_finance.db"):
    # Lazy import only when needed so that normal execution path is fast and
    # we avoid circular-import surprises.
    from synthetic_db_generator_augmented import create_augmented_database

    create_augmented_database("synthetic_finance.db")

###############################################################################
# Core tools (needed for the optimal reasoning chain)
###############################################################################

@_make_tool
def lookup_issuer_id_tool(issuer_name: str) -> int:
    """Return the internal database identifier for a given issuer.

    Args:
        issuer_name: The issuer name, case-insensitive (e.g. "Kilimanjaro").

    Returns:
        Positive integer representing the primary-key of the issuer inside the
        ``issuers`` table.
    """
    return lookup_issuer_id(issuer_name)


@_make_tool
def list_security_issuance_ids_tool(issuer_id: int) -> List[int]:
    """List all *security_issuance* record IDs for the supplied issuer.

    Args:
        issuer_id: Identifier obtained via ``lookup_issuer_id_tool``.

    Returns:
        A list of integer IDs, sorted by ``issue_date`` ascending.
    """
    return list_security_issuance_ids(issuer_id)


@_make_tool
def filter_issuance_ids_by_period_tool(
    issuance_ids: List[int],
    start_date: str,
    end_date: str,
) -> List[int]:
    """Filter issuance IDs so that only those inside the date window remain.

    Args:
        issuance_ids: The list of candidate issuance IDs.
        start_date: Inclusive lower-bound in YYYY-MM-DD format.
        end_date: Inclusive upper-bound in YYYY-MM-DD format.

    Returns:
        A list containing only the IDs whose ``issue_date`` is between the two
        bounds.
    """
    return filter_issuance_ids_by_period(issuance_ids, start_date, end_date)


@_make_tool
def list_note_ids_from_issuances_tool(issuance_ids: List[int]) -> List[int]:
    """Return the note IDs linked to the provided issuance IDs.

    Args:
        issuance_ids: Security-issuance primary keys.

    Returns:
        A list of integer note IDs.
    """
    return list_note_ids_from_issuances(issuance_ids)


@_make_tool
def get_note_details_tool(note_id: int) -> Dict[str, Any]:
    """Retrieve basic attributes for a single note.

    Args:
        note_id: Primary-key of the note whose details are requested.

    Returns:
        Dictionary with keys:
            • ``face_value_thousand`` – int
            • ``currency_code``      – str (ISO 4217)
    """
    return get_note_details(note_id)


@_make_tool
def sum_face_values_thousand_tool(note_ids: List[int]) -> int:
    """Aggregate ``face_value_thousand`` across multiple notes.

    Args:
        note_ids: List of note primary-keys whose *face values* should be
            summed (no FX conversion is performed).

    Returns:
        Integer equal to the sum of the ``face_value_thousand`` field over the
        supplied notes.  Zero is returned for an empty list.
    """
    return sum_face_values_thousand(note_ids)

###############################################################################
# Supplementary / distraction tools (not strictly required but exposed)
###############################################################################

@_make_tool
def convert_thousand_to_usd_tool(amount_thousand: int, currency_code: str) -> float:
    """Convert an amount expressed in thousands of *currency_code* to USD.

    Args:
        amount_thousand: The amount expressed in thousands of the original
            currency.
        currency_code: ISO 4217 code (e.g. "EUR", "GBP").

    Returns:
        Equivalent amount expressed in thousands of USD (float).
    """
    return convert_thousand_to_usd(amount_thousand, currency_code)


@_make_tool
def count_total_issuances_for_issuer_tool(issuer_name: str) -> int:
    """Count how many security issuances a particular issuer has on record.

    Args:
        issuer_name: Name of the issuer to query (case-insensitive).

    Returns:
        The total number of rows in ``security_issuances`` for that issuer.
    """
    return count_total_issuances_for_issuer(issuer_name)

###############################################################################
# Public list imported by agent_runner.py
###############################################################################

TOOLS = [
    lookup_issuer_id_tool,
    list_security_issuance_ids_tool,
    filter_issuance_ids_by_period_tool,
    list_note_ids_from_issuances_tool,
    get_note_details_tool,
    sum_face_values_thousand_tool,
    convert_thousand_to_usd_tool,
    count_total_issuances_for_issuer_tool,
]