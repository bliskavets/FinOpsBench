import sqlite3
from typing import Tuple, Optional, List

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level helpers (internal – NOT exposed as tools in the docstrings)
# ---------------------------------------------------------------------------

def _fetch_single_value(query: str, params: Tuple) -> Optional[float]:
    """Return the first column of the first row or ``None`` if no data."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()


def _fetch_all_rows(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Public tools – these are the callable building blocks for the agent.
# Each one contains a concise natural-language docstring explaining its use-case.
# ---------------------------------------------------------------------------

def find_obligation_id_by_name(name: str) -> int:
    """Return the unique numeric identifier of an obligation given its *exact* name.
    Example::
        find_obligation_id_by_name("long-term debt")  ->  1
    If the obligation cannot be found the tool raises an informative error."""
    query = "SELECT id FROM obligations WHERE lower(name) = lower(?)"
    oid = _fetch_single_value(query, (name,))
    if oid is None:
        raise ValueError(f"Obligation '{name}' not found in database.")
    return int(oid)


def list_all_obligation_names() -> List[str]:
    """Return a list with the *names* of every obligation stored in the database."""
    rows = _fetch_all_rows("SELECT name FROM obligations ORDER BY name", ())
    return [row[0] for row in rows]


def find_timeframe_id_by_label(label: str) -> int:
    """Return the unique identifier of a timeframe given its textual label
    (e.g. "2013-2014", "total", "2017+", ...)."""
    query = "SELECT id FROM timeframes WHERE lower(label) = lower(?)"
    tfid = _fetch_single_value(query, (label,))
    if tfid is None:
        raise ValueError(f"Timeframe label '{label}' not found.")
    return int(tfid)


def list_timeframe_labels_ordered() -> List[str]:
    """Return all timeframe labels sorted by their natural chronological order."""
    rows = _fetch_all_rows("SELECT label FROM timeframes ORDER BY sequence_order ASC")
    return [row[0] for row in rows]


def get_amount_mn_for_obligation_timeframe(
    obligation_id: int,
    timeframe_id: int,
    currency_code: str = "USD",
) -> float:
    """Return the monetary amount (in *millions*) that corresponds to a specific
    (obligation, timeframe, currency) triple.  The obligation and timeframe are
    provided through their numeric IDs (see helper tools that resolve IDs from
    labels).  The function raises if a matching row is not present."""
    query = (
        """
        SELECT amount_mn
          FROM obligation_amounts
         WHERE obligation_id = ?
           AND timeframe_id  = ?
           AND upper(currency_code) = upper(?)
        """
    )
    val = _fetch_single_value(query, (obligation_id, timeframe_id, currency_code))
    if val is None:
        raise ValueError(
            f"No amount found for obligation_id={obligation_id}, timeframe_id={timeframe_id}, currency={currency_code}."
        )
    return float(val)


def list_supported_currency_codes() -> List[str]:
    """Return all ISO currency codes present in the database (e.g. ["USD", "EUR"].)"""
    rows = _fetch_all_rows("SELECT code FROM currencies ORDER BY code")
    return [row[0] for row in rows]


def get_fx_rate_to_usd(currency_code: str) -> float:
    """Return the (synthetic) FX rate that converts one unit of *currency_code*
    into its USD equivalent.  For USD itself the rate is 1.0."""
    currency_code = currency_code.upper()
    if currency_code == "USD":
        return 1.0
    # Hard-coded illustrative rates.  They are consistent with the values stored
    # in the augmented DB so that EUR amounts convert back to the underlying USD.
    rates = {
        "EUR": 1.087,  # inverse of ~0.92 that was used when populating data
    }
    if currency_code not in rates:
        raise ValueError(f"FX rate for currency '{currency_code}' is not available.")
    return rates[currency_code]


def convert_to_usd(amount: float, currency_code: str) -> float:
    """Utility wrapper that converts *amount* expressed in *currency_code*
    into USD using the synthetic FX rates maintained by the environment."""
    rate = get_fx_rate_to_usd(currency_code)
    return round(amount * rate, 6)
