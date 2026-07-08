"""Augmented toolset for interacting with the synthetic finance database.

Compared with the base variant (tools.py) the helper routines here are geared
around **multiple** acquisitions stored in two related tables.  The goal is to
require the agent to

1. pick the correct acquisition (AES → DPL) from several distractors and
2. stitch together several calls to get to the final numeric answer.

Only tightly-scoped, read-only abstractions are exposed.  There is NO raw SQL
interface.  Agents must form multi-step plans by chaining these helpers.
"""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import List, Dict, Union, Optional, Tuple

# ---------------------------------------------------------------------------
# Locate the SQLite database (created by synthetic_db_generator_augmented.py)
# ---------------------------------------------------------------------------
_DB_PATH = Path(__file__).with_suffix(".db")  # default: tools_augmented.db → we override below

# Allow test harness / user to override via env-var so that both the generator
# and the tools can agree on the location at runtime.
if "SYNTHETIC_FINANCE_DB" in os.environ:
    _DB_PATH = Path(os.environ["SYNTHETIC_FINANCE_DB"])
else:
    # By default the DB sits next to this file with the canonical name.
    _DB_PATH = Path(__file__).with_name("synthetic_finance.db")


# Internal helper -----------------------------------------------------------

def _connect_readonly():
    """Open the sqlite DB in immutable/read-only mode."""
    # URI with query parameter `mode=ro` → raises if file missing ⇒ early fail
    uri = f"file:{_DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# Tool 1 --------------------------------------------------------------------

def list_acquisitions_by_acquirer(acquirer: str) -> List[Dict[str, Union[int, str, float]]]:
    """Return **all** acquisitions where *acquirer* matches (case-insensitive).

    Each acquisition is returned as a small dict with keys:
        id, acquirer, target, announcement_year, total_price
    The function purposefully returns *multiple* rows so that the agent has to
    inspect them and pick the right `id` for the subsequent calls.
    """
    query = (
        "SELECT id, acquirer, target, announcement_year, total_price "
        "FROM acquisitions WHERE LOWER(acquirer) = LOWER(?)"
    )
    with _connect_readonly() as con:
        cur = con.cursor()
        cur.execute(query, (acquirer,))
        rows = cur.fetchall()
    keys = ["id", "acquirer", "target", "announcement_year", "total_price"]
    return [dict(zip(keys, row)) for row in rows]


# Tool 2 --------------------------------------------------------------------

def list_line_items_for_acquisition(acquisition_id: int) -> List[Tuple[str, float]]:
    """Return **all** (item, amount) pairs for a given acquisition id."""
    query = (
        "SELECT item, amount FROM purchase_price_allocations "
        "WHERE acquisition_id = ?"
    )
    with _connect_readonly() as con:
        cur = con.cursor()
        cur.execute(query, (acquisition_id,))
        return cur.fetchall()


# Tool 3 --------------------------------------------------------------------

def get_amount_for_item(acquisition_id: int, item_name: str) -> Optional[float]:
    """Return the amount (in millions) of a specific *item_name* for the acquisition.

    Parameters
    ----------
    acquisition_id : int
        Primary key of the acquisition as returned by list_acquisitions_by_acquirer.
    item_name : str
        Exact line-item label (case-insensitive), e.g. "goodwill".
    """
    query = (
        "SELECT amount FROM purchase_price_allocations "
        "WHERE acquisition_id = ? AND LOWER(item) = LOWER(?)"
    )
    with _connect_readonly() as con:
        cur = con.cursor()
        cur.execute(query, (acquisition_id, item_name))
        row = cur.fetchone()
    return row[0] if row else None


# Tool 4 --------------------------------------------------------------------

def compute_percentage(part: Union[int, float], whole: Union[int, float], decimals: int = 0) -> str:
    """Return *part/whole* expressed as a percentage string.

    This utility purposefully decouples math from data retrieval so that the
    agent must first obtain both numbers, then call this function to format the
    final answer.
    """
    if whole == 0:
        raise ZeroDivisionError("Cannot compute percentage: denominator is 0")
    pct_value = (part / whole) * 100
    fmt = f"{{:.{decimals}f}}%" if decimals else "{:.0f}%"
    return fmt.format(round(pct_value, decimals))


# Distractor tool -----------------------------------------------------------

def get_total_purchase_price(acquisition_id: int) -> Optional[float]:
    """Return the *headline* purchase consideration for an acquisition.

    NOTE: Not required to solve the current task but may tempt naïve agents to
    use irrelevant data.  Included to add surface area and possible traps.
    """
    query = "SELECT total_price FROM acquisitions WHERE id = ?"
    with _connect_readonly() as con:
        cur = con.cursor()
        cur.execute(query, (acquisition_id,))
        row = cur.fetchone()
    return row[0] if row else None
