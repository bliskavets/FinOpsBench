from __future__ import annotations

"""tool_proxy.py
Expose the helpers from *tools_augmented.py* as **smolagents** tools so that
`agent_runner.py` can import and use them.

Important requirements imposed by *smolagents*:
1. Every public‐facing function **must** be decorated with
   `@smolagents.tools.tool` so the library can wrap it into a `Tool` object.
2. The docstring of every function that *accepts parameters* must provide a
   Google-style **Args:** section containing a description for *each* argument;
   otherwise *smolagents* will refuse to build the JSON schema.

In addition, we make sure the synthetic SQLite database exists before the very
first call – this makes the tooling robust even when the evaluation harness
runs in a completely fresh directory.
"""

from pathlib import Path
import os
import subprocess
import sys
from typing import List, Tuple, Optional

from tools_augmented import (
    list_acquisitions,
    get_acquisition_id,
    get_total_purchase_allocation,
    get_allocation_item_amount,
    list_allocation_items,
    calculate_percentage,
    get_latest_fx_rate,  # distractor
    get_recent_headlines,  # distractor
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Helper – make sure the SQLite DB exists                                     #
###############################################################################

DB_PATH = "synthetic_finance.db"  # must stay in sync with tools_augmented.py


def _ensure_database_present() -> None:
    """Generate the augmented synthetic DB on-the-fly if it is missing."""
    if os.path.exists(DB_PATH):
        return  # Already generated.

    generator_script = Path(__file__).with_name("synthetic_db_generator_augmented.py")
    subprocess.run([sys.executable, str(generator_script), "--output", DB_PATH], check=True)

###############################################################################
# Primary tools                                                               #
###############################################################################


@_make_tool
def list_acquisitions_tool() -> List[str]:
    """Return the names of all acquisitions recorded in the ledger.

    Args:
    Returns:
        A list of acquisition names sorted alphabetically.
    """
    _ensure_database_present()
    return list_acquisitions()


@_make_tool
def get_acquisition_id_tool(acquisition_name: str) -> int:  # noqa: D401
    """Resolve *acquisition_name* to its internal numeric identifier.

    Args:
        acquisition_name: Name of the acquisition (case-insensitive).

    Returns:
        Integer primary-key value of the acquisition in the database.
    """
    _ensure_database_present()
    return get_acquisition_id(acquisition_name)


@_make_tool
def get_total_purchase_allocation_tool(acquisition_id: int) -> int:
    """Return the *total purchase allocation* for the specified acquisition.

    Args:
        acquisition_id: Internal numeric ID obtained via
            `get_acquisition_id_tool`.

    Returns:
        Total purchase allocation (USD) for the acquisition.
    """
    _ensure_database_present()
    return get_total_purchase_allocation(acquisition_id)


@_make_tool
def get_allocation_item_amount_tool(acquisition_id: int, item_name: str) -> int:
    """Return the USD amount assigned to a specific allocation item.

    Args:
        acquisition_id: Internal numeric acquisition ID.
        item_name: Allocation item name, e.g. "goodwill".

    Returns:
        Dollar amount (integer) allocated to *item_name* for the acquisition.
    """
    _ensure_database_present()
    return get_allocation_item_amount(acquisition_id, item_name)


@_make_tool
def calculate_percentage_tool(numerator: int, denominator: int) -> str:
    """Compute *numerator / denominator* as a whole-number percentage string.

    Args:
        numerator: The value in the numerator of the fraction.
        denominator: The value in the denominator (must not be 0).

    Returns:
        Percentage formatted as a string with a trailing "%" (e.g. "42%").
    """
    _ensure_database_present()  # not strictly needed but harmless
    return calculate_percentage(numerator, denominator)

###############################################################################
# Supplementary / distraction tools                                          #
###############################################################################


@_make_tool
def list_allocation_items_tool(acquisition_id: int) -> List[Tuple[str, int]]:
    """Return every (item_name, amount) pair for an acquisition.

    Args:
        acquisition_id: Internal numeric acquisition ID.

    Returns:
        List of tuples where each tuple is (item_name, amount).
    """
    _ensure_database_present()
    return list_allocation_items(acquisition_id)


@_make_tool
def get_latest_fx_rate_tool(currency: str) -> float:
    """Return the most recent USD exchange rate for *currency* (distractor).

    Args:
        currency: ISO 4217 currency code (e.g. "EUR").

    Returns:
        Latest FX rate expressed as units of currency per 1 USD.
    """
    _ensure_database_present()
    return get_latest_fx_rate(currency)


@_make_tool
def get_recent_headlines_tool(acquisition_name: str, limit: int = 3) -> List[str]:
    """Return recent news headlines related to the acquisition (distractor).

    Args:
        acquisition_name: Name of the acquisition (case-insensitive).
        limit: Maximum number of headlines to return (default **3**).

    Returns:
        A list of headline strings, newest first.
    """
    _ensure_database_present()
    return get_recent_headlines(acquisition_name, limit)

###############################################################################
# The list consumed by agent_runner.py                                        #
###############################################################################

TOOLS = [
    list_acquisitions_tool,
    get_acquisition_id_tool,
    get_total_purchase_allocation_tool,
    get_allocation_item_amount_tool,
    calculate_percentage_tool,
    # –– extras -------------------------------------------------------------
    list_allocation_items_tool,
    get_latest_fx_rate_tool,
    get_recent_headlines_tool,
]
